from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import sqlite3
from urllib.parse import parse_qs, unquote, urlsplit

from catalog.db import init_db
from catalog.queries import list_devices, list_software
from catalog.assessment import assess_package_compatibility
from catalog.artifacts import get_verified_package_artifact


class Handler(BaseHTTPRequestHandler):
    def send_body(self, status: int, body: str, content_type: str = "application/json; charset=utf-8") -> None:
        raw = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def send_json(self, status: int, payload) -> None:
        self.send_body(status, json.dumps(payload, ensure_ascii=False))

    def do_GET(self) -> None:
        parsed = urlsplit(self.path)
        path = parsed.path
        try:
            if path == "/api/health":
                self.send_json(200, {"status": "ok", "project": "universal-software-store", "schema": "0.4"})
                return
            if path == "/api/devices":
                self.send_json(200, {"devices": list_devices()})
                return
            if path in ("/api/software", "/api/catalog/software"):
                self.send_json(200, {"software": list_software()})
                return
            if path.startswith("/api/packages/") and path.endswith("/download"):
                package_id = unquote(path[len("/api/packages/"):-len("/download")].strip("/"))
                if not package_id or "/" in package_id:
                    self.send_json(400, {"error": "invalid_package_id"})
                    return
                try:
                    artifact = get_verified_package_artifact(package_id)
                except FileNotFoundError:
                    self.send_json(404, {"error": "artifact_file_missing"})
                    return
                except ValueError:
                    self.send_json(409, {"error": "artifact_integrity_mismatch"})
                    return
                if artifact is None:
                    self.send_json(404, {"error": "artifact_not_found"})
                    return
                self.send_response(200)
                self.send_header("Content-Type", artifact["content_type"])
                self.send_header("Content-Length", str(artifact["size_bytes"]))
                self.send_header("Content-Disposition", f'attachment; filename="{artifact["file_name"]}"')
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                with artifact["path"].open("rb") as stream:
                    while True:
                        chunk = stream.read(1024 * 1024)
                        if not chunk:
                            break
                        self.wfile.write(chunk)
                return
            if path == "/api/compatibility":
                params = parse_qs(parsed.query)
                package_id = params.get("package_id", [None])[0]
                device_id = params.get("device_id", [None])[0]
                if not package_id or not device_id:
                    self.send_json(400, {
                        "error": "missing_parameters",
                        "required": ["package_id", "device_id"],
                    })
                    return
                try:
                    result = assess_package_compatibility(package_id, device_id)
                except KeyError as exc:
                    self.send_json(404, {"error": "catalog_item_not_found", "item": str(exc)})
                    return
                self.send_json(200, result)
                return
            if path in ("/", "/index.html"):
                from pathlib import Path
                web_file = Path(__file__).resolve().parent.parent / "web" / "index.html"
                self.send_body(200, web_file.read_text(encoding="utf-8"), "text/html; charset=utf-8")
                return
            self.send_json(404, {"error": "not_found"})
        except (OSError, ValueError, sqlite3.Error) as exc:
            self.send_json(500, {"error": "catalog_read_failed", "detail": str(exc)})

    def log_message(self, format: str, *args) -> None:
        return


def main() -> None:
    init_db()
    print("Universal Software Store: http://127.0.0.1:8090/")
    ThreadingHTTPServer(("127.0.0.1", 8090), Handler).serve_forever()


if __name__ == "__main__":
    main()
