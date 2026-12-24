"""Citation invariants and actual local source validation; no invented policy dataset."""

import json
import unittest
from copy import deepcopy
from pathlib import Path

from copilot.policy import ingest, pages_from, validate


class PolicyTests(unittest.TestCase):
    def test_actual_document_and_citations(self):
        root = Path("runtime/sources")
        if not (root / "ikea-policy.manifest.json").exists():
            self.skipTest("genuine local PDF absent")
        manifest = json.loads((root / "ikea-policy.manifest.json").read_text())
        path = root / manifest["file"]
        package = ingest(path, manifest)
        pages = pages_from(path, manifest["sha256"])
        self.assertFalse(package["executable"])
        self.assertEqual(package["status"], "draft")
        self.assertIsNone(package["effective_date"])
        self.assertTrue(package["candidates"])
        for field, value in (("page", 0), ("quote", "mismatch")):
            damaged = deepcopy(package)
            damaged["candidates"][0][field] = value
            with self.assertRaises(ValueError):
                validate(damaged, pages, manifest["sha256"])
        with self.assertRaises(ValueError):
            pages_from(path, "0" * 64)
        damaged = deepcopy(package)
        damaged["executable"] = True
        with self.assertRaises(ValueError):
            validate(damaged, pages, manifest["sha256"])
