"""Conservative SQLite dependency resolution."""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from catalog.db import DB, connect

_VERSION = re.compile(r"^\d+(?:\.\d+)*$")
_CONSTRAINT = re.compile(r"^(==|=|>=|<=|>|<)?\s*(\d+(?:\.\d+)*)$")


def _version(value: str | None) -> tuple[int, ...] | None:
    if value is None or not _VERSION.fullmatch(value.strip()):
        return None
    return tuple(int(part) for part in value.strip().split("."))


def _version_key(value: tuple[int, ...]) -> tuple[int, ...]:
    return value + (0,) * max(0, 8 - len(value))


def _matches(version: str | None, constraint: str | None) -> bool | None:
    if not constraint:
        return True
    match = _CONSTRAINT.fullmatch(constraint.strip())
    actual = _version(version)
    if not match or actual is None:
        return None
    operator, requested_text = match.groups()
    requested = _version(requested_text)
    if requested is None:
        return None
    left, right = _version_key(actual), _version_key(requested)
    return {None: left == right, "=": left == right, "==": left == right,
            ">=": left >= right, "<=": left <= right,
            ">": left > right, "<": left < right}[operator]


def resolve_package_dependencies(
    package_id: str,
    db_path: str | Path = DB,
    installed_package_ids: set[str] | None = None,
    installed_package_states: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Resolve catalog edges; device installation is a separate evidence channel.

    Supported constraints: one numeric comparator, e.g. >=1.2 or ==3.0.
    """
    with connect(db_path) as con:
        packages = {r["id"]: dict(r) for r in con.execute(
            """SELECT p.id, p.platform_id, r.version, r.software_id
               FROM packages p JOIN releases r ON r.id=p.release_id"""
        )}
        edges: dict[str, list[dict[str, Any]]] = {}
        for row in con.execute(
            """SELECT id, package_id, depends_on_package_id, software_id,
                      version_constraint, kind, optional
               FROM dependencies ORDER BY id"""
        ):
            edges.setdefault(row["package_id"], []).append(dict(row))

    if package_id not in packages:
        raise KeyError(package_id)

    memo: dict[str, str] = {}
    visiting: set[str] = set()

    def candidates_for(edge: dict[str, Any], owner: str) -> list[str]:
        if edge["depends_on_package_id"]:
            return [edge["depends_on_package_id"]]
        if edge["software_id"]:
            return [pid for pid, p in packages.items()
                    if p["software_id"] == edge["software_id"]
                    and p["platform_id"] == packages[owner]["platform_id"]]
        return []

    def resolve_node(pid: str) -> str:
        if pid in memo:
            return memo[pid]
        if pid in visiting:
            return "unknown"
        if pid not in packages:
            return "missing"
        visiting.add(pid)
        states: list[str] = []
        for edge in edges.get(pid, []):
            if edge["optional"]:
                continue
            targets = candidates_for(edge, pid)
            existing = [target for target in targets if target in packages]
            if not targets or not existing:
                states.append("missing")
                continue
            matches, uncertain = [], False
            for target in existing:
                verdict = _matches(packages[target]["version"], edge["version_constraint"])
                if verdict is None:
                    uncertain = True
                elif verdict:
                    matches.append(target)
            if uncertain or len(matches) > 1:
                states.append("unknown")
                continue
            if not matches:
                states.append("missing")
                continue
            target = matches[0]
            target_platform = packages[target]["platform_id"]
            owner_platform = packages[pid]["platform_id"]
            if not owner_platform or not target_platform or owner_platform != target_platform:
                states.append("unknown")
            else:
                states.append(resolve_node(target))
        visiting.remove(pid)
        memo[pid] = "missing" if "missing" in states else "unknown" if "unknown" in states else "resolved"
        return memo[pid]

    catalog_state = resolve_node(package_id)

    def describe(pid: str, seen: set[str]) -> list[dict[str, Any]]:
        if pid in seen:
            return []
        seen = seen | {pid}
        result = []
        for edge in edges.get(pid, []):
            item: dict[str, Any] = {
                "dependency_id": edge["id"], "kind": edge["kind"],
                "optional": bool(edge["optional"]),
                "version_constraint": edge["version_constraint"],
                "catalog_state": "unknown", "device_state": "unknown", "children": [],
            }
            targets = candidates_for(edge, pid)
            existing = [target for target in targets if target in packages]
            if not targets or not existing:
                state = "missing"
            else:
                matches, uncertain = [], False
                for target in existing:
                    verdict = _matches(packages[target]["version"], edge["version_constraint"])
                    if verdict is None:
                        uncertain = True
                    elif verdict:
                        matches.append(target)
                if uncertain or len(matches) > 1:
                    state = "unknown"
                elif not matches:
                    state = "missing"
                else:
                    target = matches[0]
                    item["package_id"] = target
                    if not packages[pid]["platform_id"] or not packages[target]["platform_id"] or packages[pid]["platform_id"] != packages[target]["platform_id"]:
                        state = "unknown"
                    else:
                        state = memo.get(target, "unknown")
                        item["children"] = describe(target, seen)
                    if installed_package_states is not None:
                        item["device_state"] = installed_package_states.get(target, "unknown")
                    elif installed_package_ids is not None:
                        item["device_state"] = "confirmed" if target in installed_package_ids else "missing"
            item["catalog_state"] = "optional_missing" if edge["optional"] and state == "missing" else state
            result.append(item)
        return result

    return {
        "package_id": package_id,
        "catalog_state": catalog_state,
        "device_state": (installed_package_states.get(package_id, "unknown") if installed_package_states is not None else
                         "unknown" if installed_package_ids is None else
                         "confirmed" if package_id in installed_package_ids else "missing"),
        "device_state_basis": "per-package inventory evidence" if installed_package_states is not None else
                              "installed_package_ids evidence" if installed_package_ids is not None else "not supplied",
        "dependencies": describe(package_id, set()),
        "limitations": [
            "Catalog resolution is not proof of installation or runtime availability.",
            "Only one numeric version comparator is supported; other syntax is unknown.",
            "Software dependencies must resolve to exactly one package for the same explicit target platform.",
            "A missing target platform prevents a positive compatibility conclusion.",
        ],
    }
