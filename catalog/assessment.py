"""Read-only package/device compatibility assessment backed by catalog evidence."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from catalog.db import DB, connect
from catalog.dependencies import resolve_package_dependencies
from catalog.inventory import get_device_inventory_evidence
from catalog.engine.rules import Package, Platform, Result, compare


def assess_package_compatibility(
    package_id: str,
    device_id: str,
    db_path: str | Path = DB,
) -> dict[str, Any]:
    """Compare a package with a device without treating catalog entries as installed.

    The target platform is read only from packages.platform_id. If it is absent,
    the result is unknown; the selected device is never used to fill it in.
    """
    with connect(db_path) as con:
        package_row = con.execute(
            """SELECT p.id, p.format, p.architecture, p.platform_id,
                      p.min_os_version, p.max_os_version, p.abi, p.min_ram_mb,
                      p.runtime, p.compatibility_layer, p.emulator,
                      tp.os_family AS target_os_family,
                      tp.os_version AS target_os_version,
                      tp.cpu_arch AS target_cpu_arch, tp.abi AS target_platform_abi
               FROM packages p
               LEFT JOIN platforms tp ON tp.id=p.platform_id
               WHERE p.id=?""",
            (package_id,),
        ).fetchone()
        device_row = con.execute(
            """SELECT d.id, d.vendor, d.model, d.memory_mb, d.metadata_json,
                      dp.id AS device_platform_id, dp.os_family, dp.os_version,
                      dp.cpu_arch, dp.abi, dp.runtimes_json
               FROM devices d
               LEFT JOIN platforms dp ON dp.id=d.platform_id
               WHERE d.id=?""",
            (device_id,),
        ).fetchone()

    if package_row is None:
        raise KeyError(f"package:{package_id}")
    if device_row is None:
        raise KeyError(f"device:{device_id}")

    catalog_dependencies = resolve_package_dependencies(package_id, db_path)
    package_ids = {package_id}

    def collect_dependency_ids(nodes):
        for node in nodes:
            if node.get("package_id"):
                package_ids.add(node["package_id"])
            collect_dependency_ids(node.get("children", []))

    collect_dependency_ids(catalog_dependencies["dependencies"])
    inventory_evidence = get_device_inventory_evidence(device_id, package_ids, db_path)
    dependency_result = resolve_package_dependencies(
        package_id, db_path, installed_package_states=inventory_evidence["states"]
    )
    dependency_states_list = []

    def collect_dependency_states(nodes):
        for node in nodes:
            if node["optional"]:
                if node["device_state"] == "confirmed":
                    collect_dependency_states(node.get("children", []))
                continue
            dependency_states_list.append(node["device_state"])
            collect_dependency_states(node.get("children", []))

    collect_dependency_states(dependency_result["dependencies"])
    dependency_states = tuple(dependency_states_list)

    if not package_row["platform_id"] or not package_row["target_os_family"]:
        result = Result("unknown", 0, "package has no explicit target platform; compatibility cannot be evaluated")
    elif not device_row["device_platform_id"] or not device_row["os_family"]:
        result = Result("unknown", 0, "device has no platform profile; compatibility cannot be evaluated")
    else:
        try:
            runtimes = json.loads(device_row["runtimes_json"] or "[]")
        except (TypeError, json.JSONDecodeError):
            runtimes = []
        if not isinstance(runtimes, list):
            runtimes = []
        try:
            metadata = json.loads(device_row["metadata_json"] or "{}")
        except (TypeError, json.JSONDecodeError):
            metadata = {}
        if not isinstance(metadata, dict):
            metadata = {}
        tools = metadata.get("available_tools", [])
        if not isinstance(tools, list):
            tools = []

        package = Package(
            os_family=package_row["target_os_family"],
            os_version=package_row["target_os_version"],
            architecture=package_row["architecture"] or package_row["target_cpu_arch"],
            fmt=package_row["format"],
            min_os_version=package_row["min_os_version"],
            max_os_version=package_row["max_os_version"],
            abi=package_row["abi"] or package_row["target_platform_abi"],
            min_ram_mb=package_row["min_ram_mb"],
            runtime=package_row["runtime"],
            compatibility_layer=package_row["compatibility_layer"],
            emulator=package_row["emulator"],
        )
        device = Platform(
            os_family=device_row["os_family"],
            os_version=device_row["os_version"],
            cpu_arch=device_row["cpu_arch"],
            abi=device_row["abi"],
            memory_mb=device_row["memory_mb"],
            runtimes=tuple(str(x) for x in runtimes),
            available_tools=tuple(str(x) for x in tools),
        )
        result = compare(package, device, dependency_states)

    return {
        "package_id": package_id,
        "device_id": device_id,
        "target_platform_id": package_row["platform_id"],
        "device_platform_id": device_row["device_platform_id"],
        "compatibility": {
            "level": result.level,
            "score": result.score,
            "reason": result.reason,
        },
        "dependency_resolution": dependency_result,
        "inventory_evidence": inventory_evidence,
        "evidence_limits": [
            "This is a static catalog assessment, not an execution test.",
            "Inventory evidence is only as reliable as the collector, package matching and declared scan coverage.",
            "The package target platform is explicit catalog data and is never inferred from the selected device.",
        ],
    }
