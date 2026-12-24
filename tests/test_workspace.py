import unittest

from copilot.workspace import records, render


class WorkspaceTests(unittest.TestCase):
    def test_routes_and_readonly(self):
        self.assertIn("read-only", render("/"))
        self.assertIn("UNKNOWN", render("/"))
        for path in ("/../../secret", "/file", "/?source=other"):
            with self.assertRaises(ValueError):
                render(path)
        self.assertIsInstance(records("cfpb"), list)
