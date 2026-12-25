import unittest
from http.server import ThreadingHTTPServer
from threading import Thread
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import ProxyHandler, Request, build_opener

from copilot.workspace import Handler, records, render


class WorkspaceTests(unittest.TestCase):
    def test_routes_and_readonly(self):
        self.assertIn("read-only", render("/"))
        self.assertIn("UNKNOWN", render("/"))
        for path in ("/../../secret", "/file", "/?source=other"):
            with self.assertRaises(ValueError):
                render(path)
        self.assertIsInstance(records("cfpb"), list)

    def test_escape_and_actual_http_methods(self):
        with patch(
            "copilot.workspace.records",
            return_value=[("edge", {"issue": "<script>alert(1)</script>"})],
        ):
            output = render("/?source=cfpb")
            self.assertNotIn("<script>", output)
            self.assertIn("&lt;script&gt;", output)
        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        opener = build_opener(ProxyHandler({}))
        url = f"http://127.0.0.1:{server.server_port}/"
        try:
            with opener.open(url, timeout=5) as response:
                self.assertEqual(response.status, 200)
                self.assertIn(b"login", response.read())
            with opener.open(
                Request(url + "login", method="HEAD"), timeout=5
            ) as response:
                self.assertEqual(response.read(), b"")
            for method in ("POST", "PUT", "PATCH", "DELETE"):
                with self.assertRaises(HTTPError) as error:
                    opener.open(Request(url, method=method), timeout=5)
                self.assertEqual(error.exception.code, 405)
        finally:
            server.shutdown()
            server.server_close()
