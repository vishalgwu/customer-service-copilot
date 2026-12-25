import tempfile
import unittest
from pathlib import Path

from copilot.export_public import export


class ExportTests(unittest.TestCase):
    def test_only_public_files(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest = export(root)
            self.assertEqual(
                set(manifest["files"]),
                {
                    "index.html",
                    "cfpb.html",
                    "uci.html",
                    "treasury.html",
                    "policy.html",
                    "investigations.html",
                },
            )
            for path in root.glob("*.html"):
                content = path.read_text(encoding="utf-8")
                self.assertNotIn('href="/login"', content)
                self.assertNotIn("reviewer_attribution", content)
                self.assertNotIn("auth.sqlite3", content)
            with self.assertRaises(ValueError):
                export(root)
