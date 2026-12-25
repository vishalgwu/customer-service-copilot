"""Temporary security principals only, using existing read-only real source tables."""

import tempfile
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import ProxyHandler, Request, build_opener

from copilot.auth import Registry
from copilot.workspace import Handler


class AuthHttpTests(unittest.TestCase):
    def test_isolation_and_logout(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "auth.db"
            registry = Registry(path)
            tokens = []
            for name, source in (("test-a", "cfpb"), ("test-b", "uci")):
                registry.user(name, name, "temporary test password")
                with registry.db:
                    registry.db.execute(
                        "INSERT INTO grants VALUES(?,?)", (name, source)
                    )
                tokens.append(registry.login(name, "temporary test password"))
            server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
            origin = f"http://127.0.0.1:{server.server_port}"
            opener = build_opener(ProxyHandler({}))
            try:
                with patch.object(Handler, "registry", lambda self: Registry(path)):
                    Thread(target=server.serve_forever, daemon=True).start()
                    for token, denied in ((tokens[0], "uci"), (tokens[1], "cfpb")):
                        for route in (
                            f"/source/{denied}",
                            f"/source/{denied}/0",
                            "/policy",
                            "/quality?tenant=other",
                        ):
                            with self.assertRaises(HTTPError) as error:
                                opener.open(
                                    Request(
                                        origin + route,
                                        headers={"Cookie": "session=" + token},
                                    ),
                                    timeout=5,
                                )
                            self.assertEqual(error.exception.code, 404)
                        response = opener.open(
                            Request(
                                origin + "/quality",
                                headers={"Cookie": "session=" + token},
                            ),
                            timeout=5,
                        )
                        self.assertEqual(response.headers["Cache-Control"], "no-store")
                        self.assertNotIn(b"validated_success", response.read())
                    for headers in (
                        {"Origin": "http://other.invalid"},
                        {"Origin": origin, "Cookie": "csrf=good"},
                    ):
                        with self.assertRaises(HTTPError) as error:
                            opener.open(
                                Request(
                                    origin + "/logout",
                                    data=b"csrf=bad",
                                    headers=headers,
                                ),
                                timeout=5,
                            )
                        self.assertEqual(error.exception.code, 403)
                    opener.open(
                        Request(
                            origin + "/logout",
                            data=b"csrf=good",
                            headers={
                                "Origin": origin,
                                "Cookie": "csrf=good; session=" + tokens[0],
                            },
                        ),
                        timeout=5,
                    ).close()
                    self.assertIsNone(registry.identity(tokens[0]))
            finally:
                server.shutdown()
                server.server_close()
                registry.db.close()
