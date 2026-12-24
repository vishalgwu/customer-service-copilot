"""Validation invariants only; no invented transaction records."""

import json
import tempfile
import unittest
from pathlib import Path

from copilot.treasury import NoRedirect, cached, fetch, normalize, query_url


class TreasuryTests(unittest.TestCase):
    def test_invalid_inputs_before_network(self):
        for limit in (0, 101, True):
            with self.assertRaises(ValueError):
                fetch(limit)
        for record in (None, {}, []):
            with self.assertRaises(ValueError):
                normalize(record)

    def test_no_redirect(self):
        with self.assertRaises(ValueError):
            NoRedirect().redirect_request()

    def test_cache_missing_scope_and_corruption(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaises(OSError):
                cached(root, 5)
            (root / "manifest.json").write_text(
                json.dumps({"source_url": query_url(4), "cache_version": 1})
            )
            with self.assertRaises(ValueError):
                cached(root, 5)
            (root / "manifest.json").write_text("broken")
            with self.assertRaises(ValueError):
                cached(root, 5)

    def test_real_cache_if_available(self):
        root = Path("runtime/treasury")
        if not (root / "manifest.json").exists():
            self.skipTest("genuine local source snapshot absent")
        result = cached(root, 5)
        self.assertTrue(result["stale"])
        self.assertEqual(result["mode"], "stale_cache")
        self.assertEqual(len(result["records"]), 5)
        with self.assertRaises(ValueError):
            cached(root, 4)
