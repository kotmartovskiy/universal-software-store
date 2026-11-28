import sqlite3
import tempfile
from contextlib import closing
import unittest
from pathlib import Path

from catalog.db import init_db
from catalog.seed import seed


class CatalogDatabaseTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "catalog.db"

    def tearDown(self):
        self.temp_dir.cleanup()

    def columns(self, con, table):
        return {row[1] for row in con.execute(f"PRAGMA table_info({table})")}

    def test_init_creates_catalog_and_compatibility_schema(self):
        init_db(self.db_path)
        with closing(sqlite3.connect(self.db_path)) as con:
            tables = {row[0] for row in con.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            )}
            self.assertTrue({"software", "platforms", "devices", "releases",
                             "packages", "compatibility", "dependencies",
                             "compatibility_tools"}.issubset(tables))
            self.assertIn("runtimes_json", self.columns(con, "platforms"))
            self.assertIn("min_os_version", self.columns(con, "packages"))
            self.assertIn("platform_id", self.columns(con, "packages"))
            self.assertIn("publisher_kind", self.columns(con, "software"))
            self.assertIn("package_artifacts", tables)

    def test_init_migrates_legacy_catalog(self):
        with closing(sqlite3.connect(self.db_path)) as con:
            con.executescript(
                """
                CREATE TABLE software(id TEXT PRIMARY KEY, name TEXT NOT NULL,
                    developer TEXT, family_id TEXT, description TEXT);
                CREATE TABLE platforms(id TEXT PRIMARY KEY, os_family TEXT NOT NULL,
                    os_version TEXT, cpu_arch TEXT, abi TEXT);
                CREATE TABLE packages(id TEXT PRIMARY KEY, release_id TEXT NOT NULL,
                    format TEXT NOT NULL, architecture TEXT, sha256 TEXT,
                    provenance TEXT, redistribution TEXT, source_url TEXT);
                """
            )
        init_db(self.db_path)
        with closing(sqlite3.connect(self.db_path)) as con:
            self.assertIn("memory_min_mb", self.columns(con, "platforms"))
            self.assertIn("runtimes_json", self.columns(con, "platforms"))
            self.assertIn("min_os_version", self.columns(con, "packages"))
            self.assertIn("platform_id", self.columns(con, "packages"))
            self.assertIn("emulator", self.columns(con, "packages"))
            self.assertIn("publisher_kind", self.columns(con, "software"))

    def test_seed_is_idempotent(self):
        seed(self.db_path)
        seed(self.db_path)
        with closing(sqlite3.connect(self.db_path)) as con:
            self.assertEqual(con.execute("SELECT COUNT(*) FROM devices").fetchone()[0], 2)
            self.assertEqual(con.execute("SELECT COUNT(*) FROM software").fetchone()[0], 4)
            self.assertEqual(con.execute("SELECT COUNT(*) FROM packages").fetchone()[0], 4)
            self.assertEqual(con.execute("SELECT COUNT(*) FROM package_identifiers").fetchone()[0], 3)
            self.assertEqual(con.execute("SELECT COUNT(*) FROM compatibility").fetchone()[0], 1)


if __name__ == "__main__":
    unittest.main()
