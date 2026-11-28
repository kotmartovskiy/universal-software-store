import tempfile
import unittest
from pathlib import Path

from catalog.db import connect
from catalog.identifiers import ANDROID_APPLICATION_ID, resolve_package_identifier
from catalog.seed import seed


class AndroidObservedCatalogSeedTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = Path(self.temp.name) / "catalog.db"
        seed(self.db)

    def tearDown(self):
        self.temp.cleanup()

    def test_exact_observed_application_and_version_match(self):
        cases = [
            ("com.openai.chatgpt", "1.2026.216", "openai-chatgpt-1.2026.216-apk"),
            ("org.telegram.messenger", "13.2.2", "telegram-android-13.2.2-apk"),
            ("com.android.chrome", "151.0.7922.137", "google-chrome-android-151.0.7922.137-apk"),
        ]
        for application_id, version, expected in cases:
            with self.subTest(application_id=application_id):
                result = resolve_package_identifier(
                    ANDROID_APPLICATION_ID, application_id, version=version, db_path=self.db
                )
                self.assertEqual(result, {"package_id": expected, "match_status": "matched"})

    def test_version_mismatch_does_not_match_observed_release(self):
        result = resolve_package_identifier(
            ANDROID_APPLICATION_ID, "com.openai.chatgpt",
            version="1.2026.215", db_path=self.db,
        )
        self.assertEqual(result, {"package_id": None, "match_status": "unmatched"})

    def test_observed_packages_have_explicit_android_target_and_unknown_redistribution(self):
        with connect(self.db) as con:
            rows = con.execute(
                """SELECT p.format, p.platform_id, p.provenance, p.redistribution
                   FROM packages p
                   WHERE p.id LIKE '%-apk' ORDER BY p.id"""
            ).fetchall()
        self.assertEqual(len(rows), 3)
        for row in rows:
            self.assertEqual(row["format"], "apk")
            self.assertEqual(row["platform_id"], "android-sdk-31-12-arm64_v8a")
            self.assertEqual(row["provenance"], "device-observation")
            self.assertEqual(row["redistribution"], "unknown")

    def test_seed_is_repeatable(self):
        seed(self.db)
        with connect(self.db) as con:
            count = con.execute("SELECT COUNT(*) FROM package_identifiers").fetchone()[0]
        self.assertEqual(count, 3)


if __name__ == "__main__":
    unittest.main()
