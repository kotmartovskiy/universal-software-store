import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from catalog.android_collector import collect_android_inventory
from catalog.db import connect
from catalog.identifiers import ANDROID_APPLICATION_ID, register_package_identifier
from catalog.inventory import get_device_inventory_evidence
from catalog.seed import seed


class FakeResult:
    def __init__(self, stdout="", returncode=0, stderr=""):
        self.stdout, self.returncode, self.stderr = stdout, returncode, stderr


class AndroidCollectorTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = Path(self.temp.name) / "catalog.db"
        seed(self.db)
        with connect(self.db) as con:
            con.execute(
                "INSERT INTO platforms (id, os_family, os_version, cpu_arch, abi) VALUES ('android-14-arm64', 'Android', '14', 'arm64-v8a', 'arm64-v8a')"
            )
            con.execute("INSERT INTO software (id, name) VALUES ('android-demo', 'Android Demo')")
            con.execute("INSERT INTO releases (id, software_id, version) VALUES ('android-demo-1', 'android-demo', '1.2')")
            con.execute(
                "INSERT INTO packages (id, release_id, format, architecture, platform_id) VALUES ('android-demo-apk', 'android-demo-1', 'apk', 'arm64-v8a', 'android-14-arm64')"
            )
        register_package_identifier(
            "android-demo-apk", ANDROID_APPLICATION_ID, "org.example.demo",
            version="1.2", db_path=self.db,
        )
        self.now = datetime(2026, 11, 28, 12, 0, tzinfo=timezone.utc)

    def tearDown(self):
        self.temp.cleanup()

    def fake_runner(self, argv, **kwargs):
        command = " ".join(argv)
        props = {
            "ro.product.manufacturer": "Example",
            "ro.product.model": "Android Test",
            "ro.product.device": "testdevice",
            "ro.build.version.release": "14",
            "ro.build.version.sdk": "34",
            "ro.product.cpu.abilist": "arm64-v8a,armeabi-v7a",
            "ro.build.fingerprint": "example/test/testdevice:14/ABC/1:user/release-keys",
        }
        for prop, value in props.items():
            if command.endswith(prop):
                return FakeResult(value + "\n")
        if "pm list users" in command:
            return FakeResult("Users:\n    UserInfo{0:Owner:13} running\n")
        if "pm list packages" in command:
            return FakeResult("package:/data/app/org.example.demo/base.apk=org.example.demo installer=com.android.vending\n")
        if "dumpsys package" in command:
            return FakeResult(
                "Packages:\n"
                "  Package [org.example.demo] (123):\n"
                "    versionCode=12 minSdk=23 targetSdk=34\n"
                "    versionName=1.2\n"
            )
        raise AssertionError(f"Unexpected ADB command: {command}")

    def test_exact_application_id_and_version_match_catalog_package(self):
        result = collect_android_inventory(
            "android-test-device", "TEST123", db_path=self.db,
            runner=self.fake_runner, observed_at=self.now,
        )
        self.assertEqual(result["status"], "complete")
        self.assertEqual(result["matched_count"], 1)
        evidence = get_device_inventory_evidence(
            "android-test-device", {"android-demo-apk"}, self.db, now=self.now
        )
        self.assertEqual(evidence["states"]["android-demo-apk"], "confirmed")
        self.assertEqual(evidence["metadata"]["sdk_int"], "34")

    def test_installer_suffix_does_not_corrupt_application_id(self):
        from catalog.android_collector import _package_names
        parsed = _package_names(
            "package:/data/app/org.example.demo/base.apk=org.example.demo installer=com.android.vending"
        )
        self.assertEqual(parsed, {"org.example.demo"})

    def test_single_segment_android_system_package_ids_are_kept(self):
        from catalog.android_collector import _package_names
        parsed = _package_names(
            "package:/system/framework/framework-res.apk=android installer=null\n"
            "package:/system/framework/framework-res-hwext.apk=androidhwext installer=null\n"
        )
        self.assertEqual(parsed, {"android", "androidhwext"})

    def test_unmapped_app_is_recorded_but_not_falsely_matched(self):
        def runner(argv, **kwargs):
            command = " ".join(argv)
            if "pm list packages" in command:
                return FakeResult("package:/data/app/org.unknown.app/base.apk=org.unknown.app installer=com.android.vending\n")
            if "dumpsys package" in command:
                return FakeResult("Package [org.unknown.app] (456): versionName=9.0\n")
            return self.fake_runner(argv, **kwargs)
        result = collect_android_inventory(
            "android-test-device", "TEST123", db_path=self.db,
            runner=runner, observed_at=self.now,
        )
        self.assertEqual(result["unmatched_count"], 1)
        with connect(self.db) as con:
            row = con.execute(
                "SELECT package_id, match_status FROM inventory_items WHERE scan_id=?",
                (result["scan_id"],),
            ).fetchone()
        self.assertIsNone(row["package_id"])
        self.assertEqual(row["match_status"], "unmatched")

    def test_user_enumeration_failure_stops_before_claiming_complete(self):
        def runner(argv, **kwargs):
            if "pm list users" in " ".join(argv):
                return FakeResult("", 1, "permission denied")
            return self.fake_runner(argv, **kwargs)
        with self.assertRaises(RuntimeError):
            collect_android_inventory(
                "android-test-device", "TEST123", db_path=self.db,
                runner=runner, observed_at=self.now,
            )


if __name__ == "__main__":
    unittest.main()
