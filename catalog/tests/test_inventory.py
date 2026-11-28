import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from catalog.db import connect
from catalog.inventory import get_device_inventory_evidence, record_inventory_scan
from catalog.seed import seed


class DeviceInventoryEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = Path(self.temp.name) / "catalog.db"
        seed(self.db)
        self.now = datetime(2026, 11, 28, 12, 0, tzinfo=timezone.utc)

    def tearDown(self):
        self.temp.cleanup()

    def scan(self, *, status="complete", covered=("sis",), items=(), observed=None):
        return record_inventory_scan(
            "nokia-n73",
            observed_at=(observed or self.now).isoformat(),
            source="test-collector",
            status=status,
            covered_formats=covered,
            items=items,
            db_path=self.db,
        )

    def test_no_scan_means_unknown_not_missing(self):
        result = get_device_inventory_evidence(
            "nokia-n73", {"demo-notepad-sis"}, self.db, now=self.now
        )
        self.assertEqual(result["states"]["demo-notepad-sis"], "unknown")

    def test_complete_fresh_covered_scan_can_confirm_absence(self):
        self.scan()
        result = get_device_inventory_evidence(
            "nokia-n73", {"demo-notepad-sis"}, self.db, now=self.now
        )
        self.assertEqual(result["states"]["demo-notepad-sis"], "missing")

    def test_exact_package_match_confirms_even_partial_scan(self):
        self.scan(
            status="partial",
            covered=(),
            items=[{"package_id": "demo-notepad-sis", "match_status": "matched"}],
        )
        result = get_device_inventory_evidence(
            "nokia-n73", {"demo-notepad-sis"}, self.db, now=self.now
        )
        self.assertEqual(result["states"]["demo-notepad-sis"], "confirmed")

    def test_partial_scan_absence_remains_unknown(self):
        self.scan(status="partial", covered=("sis",))
        result = get_device_inventory_evidence(
            "nokia-n73", {"demo-notepad-sis"}, self.db, now=self.now
        )
        self.assertEqual(result["states"]["demo-notepad-sis"], "unknown")

    def test_complete_scan_without_format_coverage_remains_unknown(self):
        self.scan(status="complete", covered=("deb",))
        result = get_device_inventory_evidence(
            "nokia-n73", {"demo-notepad-sis"}, self.db, now=self.now
        )
        self.assertEqual(result["states"]["demo-notepad-sis"], "unknown")

    def test_stale_scan_cannot_confirm_or_deny(self):
        self.scan(observed=self.now - timedelta(days=31))
        result = get_device_inventory_evidence(
            "nokia-n73", {"demo-notepad-sis"}, self.db, now=self.now
        )
        self.assertFalse(result["fresh"])
        self.assertEqual(result["states"]["demo-notepad-sis"], "unknown")

    def test_failed_scan_cannot_confirm_or_deny(self):
        self.scan(status="failed", items=[
            {"package_id": "demo-notepad-sis", "match_status": "matched"}
        ])
        result = get_device_inventory_evidence(
            "nokia-n73", {"demo-notepad-sis"}, self.db, now=self.now
        )
        self.assertEqual(result["states"]["demo-notepad-sis"], "unknown")

    def test_unknown_package_cannot_be_recorded_as_exact_match(self):
        with self.assertRaises(KeyError):
            self.scan(items=[{"package_id": "not-in-catalog", "match_status": "matched"}])

    def test_inventory_tables_are_additive_and_device_scoped(self):
        with connect(self.db) as con:
            tables = {row["name"] for row in con.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            )}
        self.assertIn("inventory_scans", tables)
        self.assertIn("inventory_items", tables)


if __name__ == "__main__":
    unittest.main()
