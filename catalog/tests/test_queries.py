import tempfile
import unittest
from pathlib import Path

from catalog.queries import list_devices, list_software
from catalog.seed import seed


class CatalogQueryTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "catalog.db"
        seed(self.db_path)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_devices_are_loaded_from_sqlite(self):
        devices = list_devices(self.db_path)
        self.assertEqual(len(devices), 2)
        nokia = next(device for device in devices if device["id"] == "nokia-n73")
        self.assertEqual(nokia["cpu"]["architecture"], "armv5")
        self.assertEqual(nokia["os"]["family"], "Symbian")
        self.assertEqual(nokia["formats"], ["sis", "jar", "jad"])

    def test_software_releases_and_packages_are_nested(self):
        software = list_software(self.db_path)
        self.assertEqual(len(software), 4)
        item = next(entry for entry in software if entry["id"] == "demo-notepad")
        self.assertEqual(item["releases"][0]["id"], "demo-notepad-1")
        self.assertEqual(item["releases"][0]["packages"][0]["id"], "demo-notepad-sis")
        self.assertEqual(item["releases"][0]["packages"][0]["provenance"], "reconstruction")
        target = item["releases"][0]["packages"][0]["target_platform"]
        self.assertEqual(target["id"], "symbian-9.1")
        self.assertEqual(target["os_family"], "Symbian")
        self.assertEqual(target["os_version"], "9.1")


if __name__ == "__main__":
    unittest.main()
