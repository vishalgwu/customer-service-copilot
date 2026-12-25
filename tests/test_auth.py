"""Ephemeral security principals only; no runtime demo identities or datasets."""

import tempfile
import unittest
from pathlib import Path

from copilot.auth import Registry


class AuthTests(unittest.TestCase):
    def test_sessions_and_grants(self):
        with tempfile.TemporaryDirectory() as d:
            r = Registry(Path(d) / "auth.db")
            try:
                r.user("principal-a", "scope-a", "long test password 1")
                r.user("principal-b", "scope-b", "long test password 2")
                self.assertIsNone(r.login("principal-a", "wrong"))
                a = r.login("principal-a", "long test password 1")
                b = r.login("principal-b", "long test password 2")
                with r.db:
                    r.db.execute("INSERT INTO grants VALUES(?,?)", ("scope-a", "cfpb"))
                self.assertEqual(r.allowed(r.identity(a)), {"cfpb"})
                self.assertEqual(r.allowed(r.identity(b)), set())
                r.revoke(a)
                self.assertIsNone(r.identity(a))
                with r.db:
                    r.db.execute("UPDATE sessions SET expires=0")
                self.assertIsNone(r.identity(b))
            finally:
                r.db.close()
