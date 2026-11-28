import sqlite3
import tempfile
import unittest
from pathlib import Path

from catalog.assessment import assess_package_compatibility
from catalog.db import connect
from catalog.seed import seed
from catalog.inventory import record_inventory_scan


class CompatibilityAssessmentTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = Path(self.temp.name) / "catalog.db"
        seed(self.db)

    def tearDown(self):
        self.temp.cleanup()

    def test_explicit_target_platform_is_used(self):
        result = assess_package_compatibility("demo-notepad-sis", "nokia-n73", self.db)
        self.assertEqual(result["target_platform_id"], "symbian-9.1")
        self.assertEqual(result["device_platform_id"], "symbian-9.1")
        self.assertEqual(result["compatibility"]["level"], "partial")
        self.assertEqual(result["dependency_resolution"]["device_state"], "unknown")

    def test_missing_package_target_platform_is_unknown_not_inferred(self):
        with connect(self.db) as con:
            con.execute("UPDATE packages SET platform_id=NULL WHERE id='demo-notepad-sis'")
        result = assess_package_compatibility("demo-notepad-sis", "nokia-n73", self.db)
        self.assertIsNone(result["target_platform_id"])
        self.assertEqual(result["compatibility"]["level"], "unknown")
        self.assertIn("no explicit target platform", result["compatibility"]["reason"])

    def test_unknown_device_platform_is_unknown(self):
        with connect(self.db) as con:
            con.execute("UPDATE devices SET platform_id=NULL WHERE id='nokia-n73'")
        result = assess_package_compatibility("demo-notepad-sis", "nokia-n73", self.db)
        self.assertEqual(result["compatibility"]["level"], "unknown")

    def test_optional_missing_dependency_does_not_reduce_assessment(self):
        baseline = assess_package_compatibility("demo-notepad-sis", "nokia-n73", self.db)
        with sqlite3.connect(self.db) as con:
            con.execute("PRAGMA foreign_keys=OFF")
            con.execute(
                """INSERT INTO dependencies
                   (package_id, depends_on_package_id, version_constraint, optional)
                   VALUES (?, ?, ?, 1)""",
                ("demo-notepad-sis", "not-in-catalog", None),
            )
        result = assess_package_compatibility("demo-notepad-sis", "nokia-n73", self.db)
        self.assertEqual(result["compatibility"], baseline["compatibility"])

    def test_inventory_evidence_is_exposed_without_inventing_dependencies(self):
        record_inventory_scan(
            "nokia-n73",
            observed_at="2026-11-28T11:00:00+00:00",
            source="test",
            status="complete",
            covered_formats=["sis"],
            items=[{"package_id": "demo-notepad-sis", "match_status": "matched"}],
            db_path=self.db,
        )
        result = assess_package_compatibility("demo-notepad-sis", "nokia-n73", self.db)
        self.assertEqual(result["inventory_evidence"]["states"]["demo-notepad-sis"], "confirmed")
        self.assertEqual(result["dependency_resolution"]["device_state"], "confirmed")

    def test_unknown_ids_raise_key_error(self):
        with self.assertRaises(KeyError):
            assess_package_compatibility("absent", "nokia-n73", self.db)
        with self.assertRaises(KeyError):
            assess_package_compatibility("demo-notepad-sis", "absent", self.db)


if __name__ == "__main__":
    unittest.main()
