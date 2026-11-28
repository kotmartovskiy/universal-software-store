import json
from pathlib import Path

from catalog.db import DB, connect, init_db


def seed(db_path: str | Path = DB) -> None:
    init_db(db_path)
    with connect(db_path) as con:
        con.execute(
            """INSERT OR IGNORE INTO platforms
               (id, os_family, os_version, cpu_arch, abi, memory_min_mb, runtimes_json)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            ("symbian-9.1", "Symbian", "9.1", "armv5", None, None, None),
        )
        con.execute(
            """INSERT OR IGNORE INTO platforms
               (id, os_family, os_version, cpu_arch, abi, memory_min_mb, runtimes_json)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            ("dos-3", "DOS", "3.x", "x86", None, None, None),
        )
        con.execute(
            """INSERT OR IGNORE INTO devices
               (id, vendor, model, platform_id, memory_mb, metadata_json)
               VALUES (?, ?, ?, ?, ?, ?)""",
            ("nokia-n73", "Nokia", "N73", "symbian-9.1", 64,
             json.dumps({"display": "240x320", "formats": ["sis", "jar", "jad"]})),
        )
        con.execute(
            """INSERT OR IGNORE INTO devices
               (id, vendor, model, platform_id, memory_mb, metadata_json)
               VALUES (?, ?, ?, ?, ?, ?)""",
            ("ibm-pc-xt", "IBM", "PC XT", "dos-3", 0,
             json.dumps({"formats": ["img", "dsk", "exe", "com"]})),
        )
        con.execute(
            """INSERT OR IGNORE INTO software
               (id, name, developer, family_id, description)
               VALUES (?, ?, ?, ?, ?)""",
            ("demo-notepad", "Demo Notepad", "Universal Store Demo", None,
             "Reference software record"),
        )
        con.execute(
            """INSERT OR IGNORE INTO releases
               (id, software_id, version, release_date, status)
               VALUES (?, ?, ?, ?, ?)""",
            ("demo-notepad-1", "demo-notepad", "1.0", "1999-01-01", "archive"),
        )
        con.execute(
            """INSERT OR IGNORE INTO packages
               (id, release_id, format, architecture, platform_id, sha256, provenance,
                redistribution, source_url, min_os_version, max_os_version,
                abi, min_ram_mb, runtime, compatibility_layer, emulator)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            ("demo-notepad-sis", "demo-notepad-1", "sis", "armv5", "symbian-9.1", None,
             "reconstruction", "unknown", None, "9.1", "9.1", None, None,
             None, None, None),
        )
        con.execute(
            """INSERT INTO compatibility
               (package_id, device_id, level, score, reason)
               SELECT ?, ?, ?, ?, ?
               WHERE NOT EXISTS (
                   SELECT 1 FROM compatibility
                   WHERE package_id = ? AND device_id = ? AND level = ?
               )""",
            ("demo-notepad-sis", "nokia-n73", "partial", 85,
             "Demo seed record; runtime and package provenance are not verified",
             "demo-notepad-sis", "nokia-n73", "partial"),
        )


if __name__ == "__main__":
    seed()
    print("Seed complete")
