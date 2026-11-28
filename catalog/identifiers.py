"""Explicit external identifiers for exact package matching."""
from pathlib import Path
from typing import Any

from catalog.db import DB, connect

ANDROID_APPLICATION_ID = "android.application_id"


def register_package_identifier(
    package_id: str, namespace: str, external_id: str, *,
    version: str | None = None, db_path: str | Path = DB,
) -> None:
    """Register an explicit identifier mapping; no fuzzy/name-based matching."""
    if not namespace.strip() or not external_id.strip():
        raise ValueError("namespace and external_id must be non-empty")
    with connect(db_path) as con:
        if con.execute("SELECT 1 FROM packages WHERE id=?", (package_id,)).fetchone() is None:
            raise KeyError(f"package:{package_id}")
        con.execute(
            """INSERT OR IGNORE INTO package_identifiers
               (package_id, namespace, external_id, version)
               VALUES (?, ?, ?, ?)""",
            (package_id, namespace.strip(), external_id.strip(), version),
        )


def resolve_package_identifier(
    namespace: str, external_id: str, *,
    version: str | None = None, db_path: str | Path = DB,
) -> dict[str, Any]:
    """Resolve only explicit mappings; multiple matches are ambiguous."""
    with connect(db_path) as con:
        rows = con.execute(
            """SELECT package_id FROM package_identifiers
               WHERE namespace=? AND external_id=?
                 AND (version IS NULL OR version=?)""",
            (namespace, external_id, version),
        ).fetchall()
    ids = sorted({row["package_id"] for row in rows})
    if len(ids) == 1:
        return {"package_id": ids[0], "match_status": "matched"}
    if len(ids) > 1:
        return {"package_id": None, "match_status": "ambiguous"}
    return {"package_id": None, "match_status": "unmatched"}
