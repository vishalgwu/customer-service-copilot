import tempfile
import unittest
from pathlib import Path

from copilot.auth import Registry
from copilot.private_runs import PrivateRuns


class PrivateRunTests(unittest.TestCase):
    def test_real_record_tenant_scope(self):
        from copilot.workspace import records

        rows = records("cfpb")
        if not rows:
            self.skipTest("genuine source absent")
        with tempfile.TemporaryDirectory() as directory:
            registry = Registry(Path(directory) / "auth.db")
            store = PrivateRuns(Path(directory) / "private.db")
            try:
                tokens = []
                for name in ("test-a", "test-b"):
                    registry.user(name, name, "temporary test password")
                    with registry.db:
                        registry.db.execute(
                            "INSERT INTO grants VALUES(?,?)", (name, "cfpb")
                        )
                    tokens.append(registry.login(name, "temporary test password"))
                key = store.create(registry, tokens[0], "cfpb", rows[0][0])
                self.assertEqual(len(store.read(registry, tokens[0], key)), 1)
                self.assertEqual(store.read(registry, tokens[1]), [])
                with self.assertRaises(ValueError):
                    store.read(registry, tokens[1], key)
                with registry.db:
                    registry.db.execute(
                        "DELETE FROM grants WHERE tenant=?", ("test-a",)
                    )
                with self.assertRaises(ValueError):
                    store.read(registry, tokens[0], key)
                registry.revoke(tokens[0])
                with self.assertRaises(ValueError):
                    store.read(registry, tokens[0])
            finally:
                registry.db.close()
