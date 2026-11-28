"""Compatibility graph migration.

The base catalog schema must exist before this migration is run.
"""

from pathlib import Path

from catalog.db import DB, migrate_database


def migrate(db_path: str | Path = DB) -> None:
    migrate_database(db_path)


if __name__ == "__main__":
    migrate()
    print("migration ok")
