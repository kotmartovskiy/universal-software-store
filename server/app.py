from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import sqlite3
from urllib.parse import urlsplit

from catalog.db import init_db
from catalog.queries import list_devices, list_software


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
        path = urlsplit(self.path).path
        try:
            if path == "/api/health":
                self.send_json(200, {"status": "ok", "project": "universal-software-store", "schema": "0.2"})
                return
            if path == "/api/devices":
                self.send_json(200, {"devices": list_devices()})
                return
            if path in ("/api/software", "/api/catalog/software"):
                self.send_json(200, {"software": list_software()})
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
        # Keep the prototype quiet; request logging will be replaced by structured audit logs.
        return


def main() -> None:
    init_db()
    print("Universal Software Store: http://127.0.0.1:8090/")
    ThreadingHTTPServer(("127.0.0.1", 8090), Handler).serve_forever()


if __name__ == "__main__":
    main()
