import hashlib
import tempfile
import unittest
from pathlib import Path

from catalog.artifacts import get_package_artifact_metadata, get_verified_package_artifact, register_package_artifact
from catalog.db import connect
from catalog.seed import seed


class PackageArtifactTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.db = self.root / "catalog.db"
        self.artifacts = self.root / "artifacts"
        seed(self.db)

    def tearDown(self):
        self.temp.cleanup()

    def mark_demo_as_first_party(self):
        with connect(self.db) as con:
            con.execute("UPDATE software SET publisher_kind='first_party' WHERE id='demo-notepad'")

    def test_registers_and_verifies_first_party_artifact(self):
        self.mark_demo_as_first_party()
        source = self.root / "demo.sis"
        payload = b"example sis package bytes"
        source.write_bytes(payload)
        result = register_package_artifact("demo-notepad-sis", source, self.db, self.artifacts)
        self.assertEqual(result["sha256"], hashlib.sha256(payload).hexdigest())
        self.assertEqual(result["size_bytes"], len(payload))
        metadata = get_package_artifact_metadata("demo-notepad-sis", self.db)
        self.assertEqual(metadata["sha256"], result["sha256"])
        stored = get_verified_package_artifact("demo-notepad-sis", self.db, self.artifacts)
        self.assertEqual(stored["path"].read_bytes(), payload)

    def test_unknown_redistribution_is_not_permission(self):
        source = self.root / "demo.sis"
        source.write_bytes(b"not authorized")
        with self.assertRaises(PermissionError):
            register_package_artifact("demo-notepad-sis", source, self.db, self.artifacts)

    def test_requires_explicit_package_target_platform(self):
        self.mark_demo_as_first_party()
        with connect(self.db) as con:
            con.execute("UPDATE packages SET platform_id=NULL WHERE id='demo-notepad-sis'")
        source = self.root / "demo.sis"
        source.write_bytes(b"package")
        with self.assertRaisesRegex(ValueError, "package_target_platform_required"):
            register_package_artifact("demo-notepad-sis", source, self.db, self.artifacts)

    def test_detects_tampering(self):
        self.mark_demo_as_first_party()
        source = self.root / "demo.sis"
        source.write_bytes(b"original")
        register_package_artifact("demo-notepad-sis", source, self.db, self.artifacts)
        stored = next(self.artifacts.rglob("*.sis"))
        stored.write_bytes(b"tampered")
        with self.assertRaisesRegex(ValueError, "artifact_integrity_mismatch"):
            get_verified_package_artifact("demo-notepad-sis", self.db, self.artifacts)


if __name__ == "__main__":
    unittest.main()
