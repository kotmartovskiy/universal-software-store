import json
import threading
import unittest
from http.server import HTTPServer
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


if __name__ == "__main__":
    unittest.main()
