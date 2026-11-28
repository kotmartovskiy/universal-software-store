"""Device inventory evidence with explicit scan coverage and freshness."""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterable
from uuid import uuid4

from catalog.db import DB, connect

VALID_SCAN_STATUSES = {"complete", "partial", "failed"}


def record_inventory_scan(
    device_id: str,
    *,
    observed_at: str,
    source: str,
    status: str,
    covered_formats: Iterable[str],
    items: Iterable[dict[str, Any]],
    db_path: str | Path = DB,
    scan_id: str | None = None,
    metadata: dict[str, Any] | None = None,
) -> str:
    """Persist one inventory snapshot. Items must be exact package-ID matches to count."""
    if status not in VALID_SCAN_STATUSES:
        raise ValueError(f"invalid inventory scan status: {status}")
    try:
        timestamp = datetime.fromisoformat(observed_at.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("observed_at must be an ISO-8601 timestamp") from exc
    if timestamp.tzinfo is None:
        raise ValueError("observed_at must include a timezone")
    coverage = sorted({str(value).strip() for value in covered_formats if str(value).strip()})
    normalized_items = list(items)
    identifier = scan_id or str(uuid4())

    with connect(db_path) as con:
        if con.execute("SELECT 1 FROM devices WHERE id=?", (device_id,)).fetchone() is None:
            raise KeyError(f"device:{device_id}")
        for item in normalized_items:
            package_id = item.get("package_id")
            if package_id is not None:
                row = con.execute(
                    "SELECT format FROM packages WHERE id=?", (package_id,)
                ).fetchone()
                if row is None:
                    raise KeyError(f"package:{package_id}")
                if item.get("package_format") and item["package_format"] != row["format"]:
                    raise ValueError("matched package format does not match catalog package")
            if item.get("match_status", "unmatched") not in {"matched", "unmatched", "ambiguous"}:
                raise ValueError("invalid match_status")
            if item.get("match_status") == "matched" and not package_id:
                raise ValueError("matched inventory item requires package_id")
        con.execute(
            """INSERT INTO inventory_scans
               (id, device_id, observed_at, source, status, coverage_json, metadata_json)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (identifier, device_id, timestamp.astimezone(timezone.utc).isoformat(),
             source, status, json.dumps(coverage), json.dumps(metadata or {}, sort_keys=True)),
        )
        for item in normalized_items:
            con.execute(
                """INSERT INTO inventory_items
                   (scan_id, package_id, package_format, external_id, name, version, match_status)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (identifier, item.get("package_id"), item.get("package_format"),
                 item.get("external_id"), item.get("name"), item.get("version"),
                 item.get("match_status", "unmatched")),
            )
    return identifier


def get_device_inventory_evidence(
    device_id: str,
    package_ids: Iterable[str],
    db_path: str | Path = DB,
    *,
    now: datetime | None = None,
    max_age_days: int = 30,
) -> dict[str, Any]:
    """Return per-package confirmed/missing/unknown using latest scan and coverage.

    Positive exact matches may be used from complete or partial fresh scans.
    Absence means missing only when a fresh complete scan explicitly covers
    that package's format. Every other absence remains unknown.
    """
    ids = sorted(set(package_ids))
    if not ids:
        return {"device_id": device_id, "scan_id": None, "states": {}, "basis": "no package ids"}
    with connect(db_path) as con:
        scan = con.execute(
            """SELECT id, observed_at, source, status, coverage_json, metadata_json
               FROM inventory_scans WHERE device_id=?
               ORDER BY observed_at DESC, id DESC LIMIT 1""",
            (device_id,),
        ).fetchone()
        formats = {
            row["id"]: row["format"]
            for row in con.execute(
                f"SELECT id, format FROM packages WHERE id IN ({','.join('?' for _ in ids)})",
                ids,
            )
        }
        if scan is None:
            return {"device_id": device_id, "scan_id": None,
                    "states": {pid: "unknown" for pid in ids}, "basis": "no inventory scan"}
        items = {
            row["package_id"] for row in con.execute(
                "SELECT DISTINCT package_id FROM inventory_items WHERE scan_id=? AND match_status='matched' AND package_id IS NOT NULL",
                (scan["id"],),
            )
        }
    try:
        observed = datetime.fromisoformat(scan["observed_at"].replace("Z", "+00:00"))
    except ValueError:
        observed = None
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None:
        raise ValueError("now must be timezone-aware")
    fresh = observed is not None and current - observed <= timedelta(days=max_age_days) and current >= observed
    try:
        coverage = json.loads(scan["coverage_json"] or "[]")
    except json.JSONDecodeError:
        coverage = []
    if not isinstance(coverage, list):
        coverage = []
    states: dict[str, str] = {}
    for package_id in ids:
        if not fresh or scan["status"] == "failed":
            states[package_id] = "unknown"
        elif package_id in items:
            states[package_id] = "confirmed"
        elif scan["status"] == "complete" and formats.get(package_id) in coverage:
            states[package_id] = "missing"
        else:
            states[package_id] = "unknown"
    return {
        "device_id": device_id,
        "scan_id": scan["id"],
        "observed_at": scan["observed_at"],
        "source": scan["source"],
        "scan_status": scan["status"],
        "covered_formats": coverage,
        "metadata": json.loads(scan["metadata_json"] or "{}"),
        "fresh": fresh,
        "states": states,
        "basis": "exact package ID matches; absence is negative evidence only for fresh complete scans covering the package format",
    }
