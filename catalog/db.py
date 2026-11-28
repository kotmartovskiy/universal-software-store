import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

ROOT = Path(__file__).resolve().parent
DB = ROOT / "store.db"
SCHEMA = ROOT / "schema.sql"


@contextmanager
def connect(db_path: str | Path = DB) -> Iterator[sqlite3.Connection]:
    con = sqlite3.connect(str(db_path))
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys=ON")
    try:
        with con:
            yield con
    finally:
        con.close()


def _ensure_columns(con: sqlite3.Connection, table: str, columns: tuple[tuple[str, str], ...]) -> None:
    existing = {row["name"] for row in con.execute(f"PRAGMA table_info({table})")}
    if not existing:
        raise RuntimeError(f"Cannot migrate missing table: {table}")
    for name, sql_type in columns:
        if name not in existing:
            con.execute(f"ALTER TABLE {table} ADD COLUMN {name} {sql_type}")


def _apply_compatibility_graph_migration(con: sqlite3.Connection) -> None:
    _ensure_columns(con, "software", (("publisher_kind", "TEXT NOT NULL DEFAULT 'unknown'"),))
    _ensure_columns(con, "platforms", (("memory_min_mb", "INTEGER"), ("runtimes_json", "TEXT")))
    _ensure_columns(
        con,
        "packages",
        (
            ("platform_id", "TEXT REFERENCES platforms(id)"), ("min_os_version", "TEXT"), ("max_os_version", "TEXT"), ("abi", "TEXT"),
            ("min_ram_mb", "INTEGER"), ("runtime", "TEXT"),
            ("compatibility_layer", "TEXT"), ("emulator", "TEXT"),
        ),
    )
    if con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='inventory_scans'").fetchone():
        _ensure_columns(con, "inventory_scans", (("metadata_json", "TEXT NOT NULL DEFAULT '{}'"),))
    con.executescript(
        """
        CREATE TABLE IF NOT EXISTS dependencies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            package_id TEXT NOT NULL,
            depends_on_package_id TEXT,
            software_id TEXT,
            version_constraint TEXT,
            kind TEXT DEFAULT 'runtime',
            optional INTEGER DEFAULT 0,
            FOREIGN KEY(package_id) REFERENCES packages(id),
            FOREIGN KEY(depends_on_package_id) REFERENCES packages(id),
            FOREIGN KEY(software_id) REFERENCES software(id)
        );
        CREATE TABLE IF NOT EXISTS compatibility_tools (
            id TEXT PRIMARY KEY, name TEXT NOT NULL, kind TEXT NOT NULL,
            source_url TEXT, description TEXT
        );
        CREATE INDEX IF NOT EXISTS idx_package_target_platform ON packages(platform_id);
        CREATE INDEX IF NOT EXISTS idx_dependencies_package ON dependencies(package_id);
        CREATE INDEX IF NOT EXISTS idx_dependencies_software ON dependencies(software_id);
        CREATE TABLE IF NOT EXISTS inventory_scans (
            id TEXT PRIMARY KEY,
            device_id TEXT NOT NULL,
            observed_at TEXT NOT NULL,
            source TEXT NOT NULL,
            status TEXT NOT NULL CHECK(status IN ('complete', 'partial', 'failed')),
            coverage_json TEXT NOT NULL DEFAULT '[]',
            metadata_json TEXT NOT NULL DEFAULT '{}',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(device_id) REFERENCES devices(id)
        );
        CREATE INDEX IF NOT EXISTS idx_inventory_scans_device_time
            ON inventory_scans(device_id, observed_at);
        CREATE TABLE IF NOT EXISTS inventory_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            scan_id TEXT NOT NULL,
            package_id TEXT,
            package_format TEXT,
            external_id TEXT,
            name TEXT,
            version TEXT,
            match_status TEXT NOT NULL DEFAULT 'unmatched'
                CHECK(match_status IN ('matched', 'unmatched', 'ambiguous')),
            FOREIGN KEY(scan_id) REFERENCES inventory_scans(id) ON DELETE CASCADE,
            FOREIGN KEY(package_id) REFERENCES packages(id)
        );
        CREATE INDEX IF NOT EXISTS idx_inventory_items_scan_package
            ON inventory_items(scan_id, package_id);
        CREATE TABLE IF NOT EXISTS package_identifiers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            package_id TEXT NOT NULL,
            namespace TEXT NOT NULL,
            external_id TEXT NOT NULL,
            version TEXT,
            FOREIGN KEY(package_id) REFERENCES packages(id) ON DELETE CASCADE,
            UNIQUE(package_id, namespace, external_id, version)
        );
        CREATE INDEX IF NOT EXISTS idx_package_identifiers_lookup
            ON package_identifiers(namespace, external_id, version);
        CREATE TABLE IF NOT EXISTS package_artifacts (
            package_id TEXT PRIMARY KEY,
            relative_path TEXT NOT NULL UNIQUE,
            file_name TEXT NOT NULL,
            size_bytes INTEGER NOT NULL CHECK(size_bytes > 0),
            sha256 TEXT NOT NULL CHECK(length(sha256) = 64),
            verified_at TEXT NOT NULL,
            FOREIGN KEY(package_id) REFERENCES packages(id) ON DELETE CASCADE
        );
        """
    )


def migrate_database(db_path: str | Path = DB) -> None:
    with connect(db_path) as con:
        _apply_compatibility_graph_migration(con)


def init_db(db_path: str | Path = DB) -> None:
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with connect(db_path) as con:
        con.executescript(SCHEMA.read_text(encoding="utf-8"))
        _apply_compatibility_graph_migration(con)


if __name__ == "__main__":
    init_db()
    print(DB)
