import hashlib
import mimetypes
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from catalog.db import DB, connect

PROJECT_ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ROOT = Path(os.environ.get("USS_ARTIFACT_ROOT", PROJECT_ROOT / "var" / "artifacts")).resolve()
REDISTRIBUTABLE_VALUES = {"allowed", "permitted", "redistributable"}


def _hash_file(path: Path) -> tuple[str, int]:
    digest = hashlib.sha256()
    size = 0
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
            size += len(chunk)
    return digest.hexdigest(), size


def register_package_artifact(package_id: str, source_path: str | Path,
                              db_path: str | Path = DB,
                              artifact_root: str | Path = ARTIFACT_ROOT) -> dict[str, Any]:
    source = Path(source_path).resolve(strict=True)
    if not source.is_file():
        raise ValueError("artifact_source_not_file")
    with connect(db_path) as con:
        row = con.execute(
            """SELECT p.format, p.platform_id, p.redistribution, s.publisher_kind
               FROM packages p JOIN releases r ON r.id=p.release_id
               JOIN software s ON s.id=r.software_id WHERE p.id=?""",
            (package_id,),
        ).fetchone()
    if row is None:
        raise KeyError(f"package:{package_id}")
    if not row["platform_id"]:
        raise ValueError("package_target_platform_required")
    if row["publisher_kind"] != "first_party" and row["redistribution"] not in REDISTRIBUTABLE_VALUES:
        raise PermissionError("redistribution_not_authorized")
    if row["format"].lower() == "apk" and source.suffix.lower() != ".apk":
        raise ValueError("artifact_extension_does_not_match_package_format")

    root = Path(artifact_root).resolve()
    root.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=".incoming-", dir=root)
    os.close(fd)
    temp_path = Path(temp_name)
    try:
        digest = hashlib.sha256()
        size = 0
        with source.open("rb") as src, temp_path.open("wb") as dst:
            for chunk in iter(lambda: src.read(1024 * 1024), b""):
                dst.write(chunk)
                digest.update(chunk)
                size += len(chunk)
            dst.flush()
            os.fsync(dst.fileno())
        if size == 0:
            raise ValueError("artifact_empty")
        sha256 = digest.hexdigest()
        relative_path = Path(sha256[:2]) / f"{sha256}{source.suffix.lower()}"
        destination = (root / relative_path).resolve()
        if not destination.is_relative_to(root):
            raise ValueError("artifact_path_outside_store")
        destination.parent.mkdir(parents=True, exist_ok=True)
        temp_path.replace(destination)
        verified_at = datetime.now(timezone.utc).isoformat()
        safe_file_name = source.name.replace("\\r", "").replace("\\n", "").replace('"', "'")
        with connect(db_path) as con:
            con.execute(
                """INSERT INTO package_artifacts
                   (package_id, relative_path, file_name, size_bytes, sha256, verified_at)
                   VALUES (?, ?, ?, ?, ?, ?)
                   ON CONFLICT(package_id) DO UPDATE SET
                     relative_path=excluded.relative_path, file_name=excluded.file_name,
                     size_bytes=excluded.size_bytes, sha256=excluded.sha256,
                     verified_at=excluded.verified_at""",
                (package_id, relative_path.as_posix(), safe_file_name, size, sha256, verified_at),
            )
            con.execute("UPDATE packages SET sha256=? WHERE id=?", (sha256, package_id))
        return {"package_id": package_id, "file_name": safe_file_name, "size_bytes": size,
                "sha256": sha256, "verified_at": verified_at,
                "download_url": f"/api/packages/{package_id}/download"}
    finally:
        if temp_path.exists():
            temp_path.unlink()


def get_package_artifact_metadata(package_id: str, db_path: str | Path = DB) -> dict[str, Any] | None:
    with connect(db_path) as con:
        row = con.execute(
            "SELECT file_name,size_bytes,sha256,verified_at FROM package_artifacts WHERE package_id=?",
            (package_id,),
        ).fetchone()
    if row is None:
        return None
    return {"file_name": row["file_name"], "size_bytes": row["size_bytes"],
            "sha256": row["sha256"], "verified_at": row["verified_at"],
            "download_url": f"/api/packages/{package_id}/download"}


def get_verified_package_artifact(package_id: str, db_path: str | Path = DB,
                                  artifact_root: str | Path = ARTIFACT_ROOT) -> dict[str, Any] | None:
    with connect(db_path) as con:
        row = con.execute(
            "SELECT relative_path,file_name,size_bytes,sha256 FROM package_artifacts WHERE package_id=?",
            (package_id,),
        ).fetchone()
    if row is None:
        return None
    root = Path(artifact_root).resolve()
    path = (root / row["relative_path"]).resolve()
    if not path.is_relative_to(root):
        raise ValueError("artifact_path_outside_store")
    if not path.is_file():
        raise FileNotFoundError("artifact_file_missing")
    actual_hash, actual_size = _hash_file(path)
    if actual_hash != row["sha256"] or actual_size != row["size_bytes"]:
        raise ValueError("artifact_integrity_mismatch")
    return {"path": path, "file_name": row["file_name"], "size_bytes": row["size_bytes"],
            "sha256": row["sha256"],
            "content_type": ("application/vnd.android.package-archive" if row["file_name"].lower().endswith(".apk") else (mimetypes.guess_type(row["file_name"])[0] or "application/octet-stream"))}
