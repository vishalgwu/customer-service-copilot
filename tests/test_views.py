import unittest

from copilot.views import esc
from copilot.workspace import render


class ViewsTests(unittest.TestCase):
    def test_source_routes_and_units(self):
        for source in ("cfpb", "uci", "treasury"):
            self.assertIn("source explorer", render("/source/" + source))
        self.assertIn("USD MILLIONS", render("/source/treasury"))
        self.assertIn("NOT captured", render("/source/uci"))
        self.assertIn("Source field", render("/source/uci/0"))
        for path in (
            "/source/other",
            "/source/uci/9999",
            "/source/uci/../../file",
            "/source/uci?page=-1",
            "/source/uci?sql=bad",
        ):
            with self.assertRaises(ValueError):
                render(path)
        self.assertEqual(esc("<script>"), "&lt;script&gt;")
