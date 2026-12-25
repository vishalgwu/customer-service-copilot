import tempfile
import unittest
from pathlib import Path

from copilot.auth import Registry
from copilot.preview import render_preview


class LifecyclePreviewTests(unittest.TestCase):
    def test_lifecycle(self):
        with tempfile.TemporaryDirectory() as directory:
            r = Registry(Path(directory) / "auth.db")
            try:
                r.user("test-principal", "test-scope", "initial test password")
                old = r.login("test-principal", "initial test password")
                r.lifecycle("disable-user", "test-principal")
                self.assertIsNone(r.identity(old))
                self.assertIsNone(r.login("test-principal", "initial test password"))
                r.lifecycle("enable-user", "test-principal")
                self.assertIsNone(r.identity(old))
                token = r.login("test-principal", "initial test password")
                salt = r.db.execute("SELECT salt FROM users").fetchone()[0]
                r.lifecycle(
                    "reset-password", "test-principal", "replacement test password"
                )
                self.assertIsNone(r.identity(token))
                self.assertIsNone(r.login("test-principal", "initial test password"))
                self.assertIsNotNone(
                    r.login("test-principal", "replacement test password")
                )
                self.assertNotEqual(
                    salt, r.db.execute("SELECT salt FROM users").fetchone()[0]
                )
                with self.assertRaises(ValueError):
                    r.lifecycle("disable-user", "absent")
            finally:
                r.db.close()

    def test_preview_schema(self):
        page = render_preview("/preview")
        self.assertIn("public evidence", page)
        for forbidden in (
            "reviewer_attribution",
            "business_start",
            "password",
            "session=",
        ):
            self.assertNotIn(forbidden, page)
        for path in (
            "/preview/private",
            "/preview?tenant=other",
            "/preview/../../policy",
        ):
            with self.assertRaises(ValueError):
                render_preview(path)
