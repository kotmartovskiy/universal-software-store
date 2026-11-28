import json
import tempfile
import threading
import unittest
from http.server import HTTPServer
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import urlopen
from unittest.mock import patch

from server.app import Handler


class CompatibilityApiTests(unittest.TestCase):
    def setUp(self):
        self.server = HTTPServer(("127.0.0.1", 0), Handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base = f"http://127.0.0.1:{self.server.server_port}"

    def tearDown(self):
        self.server.shutdown()
        self.thread.join(timeout=2)
        self.server.server_close()

    def test_missing_query_parameters_return_400(self):
        with self.assertRaises(HTTPError) as ctx:
            urlopen(self.base + "/api/compatibility?package_id=p")
        self.assertEqual(ctx.exception.code, 400)
        payload = json.loads(ctx.exception.read())
        self.assertEqual(payload["error"], "missing_parameters")

    def test_unknown_catalog_item_returns_404(self):
        with patch("server.app.assess_package_compatibility", side_effect=KeyError("package:absent")):
            with self.assertRaises(HTTPError) as ctx:
                urlopen(self.base + "/api/compatibility?package_id=absent&device_id=d")
        self.assertEqual(ctx.exception.code, 404)
        self.assertEqual(json.loads(ctx.exception.read())["error"], "catalog_item_not_found")

    def test_valid_request_returns_read_only_assessment_shape(self):
        expected = {
            "package_id": "p", "device_id": "d",
            "compatibility": {"level": "partial", "score": 80, "reason": "static evidence"},
        }
        with patch("server.app.assess_package_compatibility", return_value=expected) as assess:
            with urlopen(self.base + "/api/compatibility?package_id=p&device_id=d") as response:
                self.assertEqual(response.status, 200)
                self.assertEqual(json.loads(response.read()), expected)
        assess.assert_called_once_with("p", "d")

    def test_package_download_returns_registered_bytes(self):
        with tempfile.TemporaryDirectory() as temp:
            artifact_path = Path(temp) / "client.apk"
            artifact_path.write_bytes(b"APK test bytes")
            artifact = {
                "path": artifact_path,
                "file_name": "client.apk",
                "size_bytes": artifact_path.stat().st_size,
                "content_type": "application/vnd.android.package-archive",
            }
            with patch("server.app.get_verified_package_artifact", return_value=artifact):
                with urlopen(self.base + "/api/packages/test-package/download") as response:
                    self.assertEqual(response.status, 200)
                    self.assertEqual(response.read(), b"APK test bytes")
                    self.assertEqual(response.headers["Content-Disposition"], 'attachment; filename="client.apk"')

    def test_package_without_artifact_returns_404(self):
        with patch("server.app.get_verified_package_artifact", return_value=None):
            with self.assertRaises(HTTPError) as ctx:
                urlopen(self.base + "/api/packages/absent/download")
        self.assertEqual(ctx.exception.code, 404)
        self.assertEqual(json.loads(ctx.exception.read())["error"], "artifact_not_found")


if __name__ == "__main__":
    unittest.main()
