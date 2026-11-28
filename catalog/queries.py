import json
from pathlib import Path
from typing import Any

from catalog.db import DB, connect


def _decode_json(value: str | None, fallback: Any) -> Any:
    if not value:
        return fallback
    try:
        return json.loads(value)
    except (TypeError, json.JSONDecodeError):
        return fallback


def list_devices(db_path: str | Path = DB) -> list[dict[str, Any]]:
    with connect(db_path) as con:
        rows = con.execute(
            """SELECT d.id, d.vendor, d.model, d.memory_mb, d.metadata_json,
                      p.os_family, p.os_version, p.cpu_arch, p.abi, p.runtimes_json
               FROM devices AS d
               LEFT JOIN platforms AS p ON p.id = d.platform_id
               ORDER BY d.vendor, d.model"""
        ).fetchall()

    devices = []
    for row in rows:
        metadata = _decode_json(row["metadata_json"], {})
        if not isinstance(metadata, dict):
            metadata = {}
        runtimes = _decode_json(row["runtimes_json"], [])
        if not isinstance(runtimes, list):
            runtimes = []
        devices.append(
            {
                "id": row["id"],
                "vendor": row["vendor"],
                "model": row["model"],
                "cpu": {
                    "architecture": row["cpu_arch"],
                    "family": metadata.get("cpu_family"),
                },
                "os": {
                    "family": row["os_family"],
                    "version": row["os_version"],
                },
                "abi": row["abi"],
                "runtimes": runtimes,
                "memory_mb": row["memory_mb"],
                "display": metadata.get("display"),
                "formats": metadata.get("formats", []),
            }
        )
    return devices


def list_software(db_path: str | Path = DB) -> list[dict[str, Any]]:
    with connect(db_path) as con:
        rows = con.execute(
            """SELECT
                   s.id AS software_id, s.name, s.developer, s.family_id, s.description, s.publisher_kind,
                   r.id AS release_id, r.version, r.release_date, r.status,
                   p.id AS package_id, p.format, p.architecture, p.platform_id AS target_platform_id,
                   tp.os_family AS target_os_family, tp.os_version AS target_os_version,
                   tp.cpu_arch AS target_cpu_arch, tp.abi AS target_abi, tp.runtimes_json AS target_runtimes_json,
                   p.sha256,
                   p.provenance, p.redistribution, p.source_url,
                   p.min_os_version, p.max_os_version, p.abi, p.min_ram_mb,
                   p.runtime, p.compatibility_layer, p.emulator,
                   a.file_name AS artifact_file_name, a.size_bytes AS artifact_size_bytes,
                   a.sha256 AS artifact_sha256, a.verified_at AS artifact_verified_at
               FROM software AS s
               LEFT JOIN releases AS r ON r.software_id = s.id
               LEFT JOIN packages AS p ON p.release_id = r.id
               LEFT JOIN platforms AS tp ON tp.id = p.platform_id
               LEFT JOIN package_artifacts AS a ON a.package_id = p.id
               ORDER BY s.name, r.release_date, r.version, p.id"""
        ).fetchall()

    software_by_id: dict[str, dict[str, Any]] = {}
    for row in rows:
        item = software_by_id.setdefault(
            row["software_id"],
            {
                "id": row["software_id"],
                "name": row["name"],
                "developer": row["developer"],
                "family_id": row["family_id"],
                "description": row["description"],
                "publisher_kind": row["publisher_kind"],
                "releases": [],
            },
        )
        if row["release_id"] is None:
            continue

        release_by_id = {release["id"]: release for release in item["releases"]}
        release = release_by_id.get(row["release_id"])
        if release is None:
            release = {
                "id": row["release_id"],
                "version": row["version"],
                "release_date": row["release_date"],
                "status": row["status"],
                "packages": [],
            }
            item["releases"].append(release)

        if row["package_id"] is not None:
            release["packages"].append(
                {
                    "id": row["package_id"],
                    "format": row["format"],
                    "target_platform": (
                        {
                            "id": row["target_platform_id"],
                            "os_family": row["target_os_family"],
                            "os_version": row["target_os_version"],
                            "cpu_architecture": row["target_cpu_arch"],
                            "abi": row["target_abi"],
                            "runtimes": _decode_json(row["target_runtimes_json"], []),
                        }
                        if row["target_platform_id"] is not None else None
                    ),
                    "architecture": row["architecture"],
                    "sha256": row["sha256"],
                    "provenance": row["provenance"],
                    "redistribution": row["redistribution"],
                    "source_url": row["source_url"],
                    "min_os_version": row["min_os_version"],
                    "max_os_version": row["max_os_version"],
                    "abi": row["abi"],
                    "min_ram_mb": row["min_ram_mb"],
                    "runtime": row["runtime"],
                    "compatibility_layer": row["compatibility_layer"],
                    "emulator": row["emulator"],
                    "artifact": (
                        {
                            "file_name": row["artifact_file_name"],
                            "size_bytes": row["artifact_size_bytes"],
                            "sha256": row["artifact_sha256"],
                            "verified_at": row["artifact_verified_at"],
                            "download_url": "/api/packages/" + row["package_id"] + "/download",
                        }
                        if row["artifact_sha256"] is not None else None
                    ),
                }
            )

    return list(software_by_id.values())
