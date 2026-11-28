"""Read-only Android inventory collector using an authorized ADB connection."""
from __future__ import annotations

import argparse
import json
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from catalog.db import DB, connect
from catalog.identifiers import ANDROID_APPLICATION_ID, resolve_package_identifier
from catalog.inventory import record_inventory_scan


def _adb(adb: str, serial: str, args: list[str], runner: Any) -> str:
    result = runner([adb, "-s", serial, *args], capture_output=True, text=True, timeout=90, check=False)
    if result.returncode:
        raise RuntimeError((result.stderr or result.stdout or "ADB command failed").strip())
    return result.stdout or ""


def _read_properties(adb: str, serial: str, runner: Any) -> dict[str, str]:
    keys = {
        "manufacturer": "ro.product.manufacturer",
        "model": "ro.product.model",
        "device": "ro.product.device",
        "android_release": "ro.build.version.release",
        "sdk_int": "ro.build.version.sdk",
        "abi_list": "ro.product.cpu.abilist",
        "fingerprint": "ro.build.fingerprint",
    }
    values = {key: _adb(adb, serial, ["shell", "getprop", prop], runner).strip()
              for key, prop in keys.items()}
    if not values["manufacturer"] or not values["model"] or not values["sdk_int"]:
        raise RuntimeError("ADB returned incomplete Android device properties")
    return values


def _user_ids(output: str) -> list[int]:
    return sorted({int(x) for x in re.findall(r"UserInfo\{(\d+):", output)})


def _package_names(output: str) -> set[str]:
    result = set()
    for line in output.splitlines():
        line = line.strip()
        if not line.startswith("package:"):
            continue
        value = line[len("package:"):]
        if "=" in value:
            match = re.search(r"=([A-Za-z0-9_]+(?:\.[A-Za-z0-9_]+)*)(?:\s|$)", value)
            value = match.group(1) if match else ""
        else:
            value = value.split()[0] if value.split() else ""
        if value and re.fullmatch(r"[A-Za-z0-9_]+(?:\.[A-Za-z0-9_]+)*", value):
            result.add(value)
    return result


def _versions(dumpsys: str) -> dict[str, str]:
    """Extract versionName from PackageManager's per-package dumpsys blocks."""
    result = {}
    chunks = re.split(r"(?m)^\s*Package \[", dumpsys)
    for chunk in chunks[1:]:
        match = re.match(r"([^\]]+)\]", chunk)
        if not match:
            continue
        package_name = match.group(1).strip()
        version = re.search(r"\bversionName=([^\s]+)", chunk)
        if version and version.group(1) not in {"null", "unknown"}:
            result[package_name] = version.group(1)
    return result


def _ensure_android_device(db_path: str | Path, device_id: str, props: dict[str, str]) -> None:
    abis = [x.strip() for x in props["abi_list"].split(",") if x.strip()]
    primary_abi = abis[0] if abis else None
    sdk = props["sdk_int"]
    abi_key = (primary_abi or "unknown").replace("-", "_").replace(".", "_")
    version_key = (props["android_release"] or "unknown").replace(".", "_").replace("-", "_")
    platform_id = f"android-sdk-{sdk}-{version_key}-{abi_key}"
    metadata = {
        "android_sdk_int": sdk,
        "android_device_codename": props["device"],
        "android_abi_list": abis,
        "build_fingerprint": props["fingerprint"],
    }
    with connect(db_path) as con:
        existing = con.execute(
            """SELECT d.metadata_json, p.os_family FROM devices d
               LEFT JOIN platforms p ON p.id=d.platform_id WHERE d.id=?""",
            (device_id,),
        ).fetchone()
        if existing and existing["os_family"] not in (None, "Android"):
            raise ValueError(f"device ID {device_id!r} is already assigned to a non-Android platform")
        con.execute(
            """INSERT INTO platforms (id, os_family, os_version, cpu_arch, abi, runtimes_json)
               VALUES (?, 'Android', ?, ?, ?, '[]')
               ON CONFLICT(id) DO UPDATE SET os_version=excluded.os_version,
                 cpu_arch=excluded.cpu_arch, abi=excluded.abi""",
            (platform_id, props["android_release"], primary_abi, primary_abi),
        )
        old = {}
        if existing:
            try:
                old = json.loads(existing["metadata_json"] or "{}")
            except json.JSONDecodeError:
                old = {}
        old.update(metadata)
        con.execute(
            """INSERT INTO devices (id, vendor, model, platform_id, memory_mb, metadata_json)
               VALUES (?, ?, ?, ?, NULL, ?)
               ON CONFLICT(id) DO UPDATE SET vendor=excluded.vendor, model=excluded.model,
                 platform_id=excluded.platform_id, metadata_json=excluded.metadata_json""",
            (device_id, props["manufacturer"], props["model"], platform_id,
             json.dumps(old, sort_keys=True)),
        )


def collect_android_inventory(
    device_id: str,
    serial: str,
    *,
    db_path: str | Path = DB,
    adb: str = "adb",
    runner: Any = subprocess.run,
    observed_at: datetime | None = None,
) -> dict[str, Any]:
    """Enumerate installed packages for all users visible to Android shell."""
    props = _read_properties(adb, serial, runner)
    _ensure_android_device(db_path, device_id, props)
    users = _user_ids(_adb(adb, serial, ["shell", "pm", "list", "users"], runner))
    if not users:
        raise RuntimeError("Android user enumeration returned no users; no complete scan recorded")

    packages_by_user: dict[str, list[int]] = {}
    errors = []
    for user_id in users:
        try:
            output = _adb(
                adb, serial,
                ["shell", "pm", "list", "packages", "--user", str(user_id), "-f", "-i"],
                runner,
            )
            for app_id in _package_names(output):
                packages_by_user.setdefault(app_id, []).append(user_id)
        except RuntimeError as exc:
            errors.append(f"user {user_id}: {exc}")

    metadata_error = None
    try:
        dumpsys = _adb(adb, serial, ["shell", "dumpsys", "package"], runner)
        versions = _versions(dumpsys)
    except RuntimeError as exc:
        versions = {}
        metadata_error = str(exc)
    items = []
    for app_id in sorted(packages_by_user):
        version = versions.get(app_id)
        match = resolve_package_identifier(
            ANDROID_APPLICATION_ID, app_id, version=version, db_path=db_path
        )
        package_id = match["package_id"]
        package_format = "apk"
        if package_id:
            with connect(db_path) as con:
                row = con.execute("SELECT format FROM packages WHERE id=?", (package_id,)).fetchone()
            if row is None or row["format"].lower() != "apk":
                package_id = None
                match = {"package_id": None, "match_status": "unmatched"}
            else:
                package_format = row["format"]
        items.append({
            "package_id": package_id,
            "package_format": package_format,
            "external_id": app_id,
            "name": app_id,
            "version": version,
            "match_status": match["match_status"],
        })

    status = "complete" if not errors else "partial"
    scan_id = record_inventory_scan(
        device_id,
        observed_at=(observed_at or datetime.now(timezone.utc)).isoformat(),
        source="adb-package-manager",
        status=status,
        covered_formats=["apk"] if status == "complete" else [],
        items=items,
        db_path=db_path,
        metadata={
            **props,
            "adb_serial": serial,
            "android_users": users,
            "package_count": len(packages_by_user),
            "version_metadata_count": len(versions),
            "collection_errors": errors,
            "package_metadata_error": metadata_error,
            "scope": "packages visible to Android shell for all enumerated users",
        },
    )
    return {
        "scan_id": scan_id,
        "device_id": device_id,
        "status": status,
        "package_count": len(packages_by_user),
        "matched_count": sum(x["match_status"] == "matched" for x in items),
        "ambiguous_count": sum(x["match_status"] == "ambiguous" for x in items),
        "unmatched_count": sum(x["match_status"] == "unmatched" for x in items),
        "users": users,
        "errors": errors,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Read-only Android inventory via ADB")
    parser.add_argument("--device-id", required=True, help="Stable catalog device ID")
    parser.add_argument("--serial", required=True, help="Serial shown by adb devices")
    parser.add_argument("--adb", default="adb", help="ADB executable")
    parser.add_argument("--db", default=str(DB), help="SQLite catalog database")
    args = parser.parse_args()
    result = collect_android_inventory(
        args.device_id, args.serial, db_path=args.db, adb=args.adb
    )
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
