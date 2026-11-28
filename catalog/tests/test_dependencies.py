import sqlite3
import tempfile
import unittest
from pathlib import Path

from catalog.db import init_db, connect
from catalog.dependencies import resolve_package_dependencies


class DependencyResolutionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = Path(self.temp.name) / "catalog.db"
        init_db(self.db)
        with connect(self.db) as con:
            con.executemany("INSERT INTO platforms(id, os_family) VALUES (?, ?)",
                            [("p", "Linux"), ("other", "Windows")])
            con.executemany("INSERT INTO software(id, name) VALUES (?, ?)",
                            [("root", "Root"), ("lib", "Library")])
            con.executemany("INSERT INTO releases(id, software_id, version) VALUES (?, ?, ?)",
                            [("r0", "root", "1.0"), ("r1", "lib", "1.2"), ("r2", "lib", "2.0")])
            con.executemany(
                "INSERT INTO packages(id, release_id, format, platform_id) VALUES (?, ?, ?, ?)",
                [("root-pkg", "r0", "deb", "p"), ("lib-pkg", "r1", "deb", "p"),
                 ("lib-v2", "r2", "deb", "p"), ("foreign-lib", "r1", "deb", "other")],
            )

    def tearDown(self):
        self.temp.cleanup()

    def add_dependency(self, package, package_target=None, software_target=None,
                       constraint=None, optional=0):
        if package_target and package_target not in {"root-pkg", "lib-pkg", "lib-v2", "foreign-lib"}:
            # Simulate a dangling legacy reference; current schema normally blocks this via FK.
            with sqlite3.connect(self.db) as con:
                con.execute("PRAGMA foreign_keys=OFF")
                con.execute(
                    """INSERT INTO dependencies
                       (package_id, depends_on_package_id, software_id, version_constraint, optional)
                       VALUES (?, ?, ?, ?, ?)""",
                    (package, package_target, software_target, constraint, optional),
                )
        else:
            with connect(self.db) as con:
                con.execute(
                    """INSERT INTO dependencies
                       (package_id, depends_on_package_id, software_id, version_constraint, optional)
                       VALUES (?, ?, ?, ?, ?)""",
                    (package, package_target, software_target, constraint, optional),
                )

    def test_direct_dependency_resolves_without_claiming_installation(self):
        self.add_dependency("root-pkg", package_target="lib-pkg")
        result = resolve_package_dependencies("root-pkg", self.db)
        self.assertEqual(result["catalog_state"], "resolved")
        self.assertEqual(result["device_state"], "unknown")
        self.assertEqual(result["dependencies"][0]["catalog_state"], "resolved")

    def test_software_dependency_version_selects_unique_package(self):
        self.add_dependency("root-pkg", software_target="lib", constraint="==1.2")
        result = resolve_package_dependencies("root-pkg", self.db)
        self.assertEqual(result["catalog_state"], "resolved")
        self.assertEqual(result["dependencies"][0]["package_id"], "lib-pkg")

    def test_ambiguous_software_dependency_is_unknown(self):
        self.add_dependency("root-pkg", software_target="lib", constraint=">=1.1")
        self.assertEqual(resolve_package_dependencies("root-pkg", self.db)["catalog_state"], "unknown")

    def test_unsupported_constraint_is_unknown(self):
        self.add_dependency("root-pkg", software_target="lib", constraint="^1.2")
        self.assertEqual(resolve_package_dependencies("root-pkg", self.db)["catalog_state"], "unknown")

    def test_optional_missing_does_not_fail_root(self):
        self.add_dependency("root-pkg", package_target="absent", optional=1)
        result = resolve_package_dependencies("root-pkg", self.db)
        self.assertEqual(result["catalog_state"], "resolved")
        self.assertEqual(result["dependencies"][0]["catalog_state"], "optional_missing")

    def test_missing_required_catalog_dependency_is_reported(self):
        self.add_dependency("root-pkg", package_target="absent")
        self.assertEqual(resolve_package_dependencies("root-pkg", self.db)["catalog_state"], "missing")

    def test_cycle_is_unknown(self):
        self.add_dependency("root-pkg", package_target="lib-pkg")
        self.add_dependency("lib-pkg", package_target="root-pkg")
        self.assertEqual(resolve_package_dependencies("root-pkg", self.db)["catalog_state"], "unknown")

    def test_installed_evidence_is_separate(self):
        self.add_dependency("root-pkg", package_target="lib-pkg")
        result = resolve_package_dependencies("root-pkg", self.db, {"root-pkg", "lib-pkg"})
        self.assertEqual(result["catalog_state"], "resolved")
        self.assertEqual(result["device_state"], "confirmed")
        self.assertEqual(result["dependencies"][0]["device_state"], "confirmed")

    def test_missing_target_platform_is_unknown(self):
        with connect(self.db) as con:
            con.execute("UPDATE packages SET platform_id=NULL WHERE id='lib-pkg'")
        self.add_dependency("root-pkg", package_target="lib-pkg")
        self.assertEqual(resolve_package_dependencies("root-pkg", self.db)["catalog_state"], "unknown")


if __name__ == "__main__":
    unittest.main()
