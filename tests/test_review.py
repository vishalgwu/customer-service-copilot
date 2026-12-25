import unittest

from copilot.review import blockers, history_valid, template


class ReviewTests(unittest.TestCase):
    def test_real_enrichment_preserves_authority(self):
        from pathlib import Path

        from copilot.review import enrich_source, source

        if not Path("runtime/policy/review.json").exists():
            self.skipTest("actual source absent")
        package, pages = source()
        review = template(package)
        enriched = enrich_source(review, package, pages)
        self.assertEqual(enrich_source(enriched, package, pages), enriched)
        self.assertEqual(enriched["scope"], review["scope"])
        self.assertIsNone(enriched["reviewer_attribution"])
        self.assertFalse(enriched["full_document_reviewed"])
        self.assertFalse(enriched["executable"])
        for item in enriched["exception_review"].values():
            self.assertFalse(item["reviewed"])
            self.assertIsNone(item["rationale"])
        review["source_hash"] = "changed"
        with self.assertRaises(ValueError):
            enrich_source(review, package, pages)

    def test_empty_review_fails_closed(self):
        package = {"source_hash": "source", "candidates": []}
        review = template(package)
        result = blockers(review, package, [])
        self.assertIn("scope:merchant_legal_entity", result)
        self.assertIn("unresolved_items", result)
        self.assertFalse(review["executable"])
        review["source_hash"] = "changed"
        self.assertIn("source_changed_review_invalid", blockers(review, package, []))
        review["business_start"] = "2026-12-24"
        review["business_end"] = "2025-01-01"
        self.assertIn("end_before_start", blockers(review, package, []))
        review["executable"] = True
        self.assertIn("execution_must_remain_disabled", blockers(review, package, []))
        self.assertTrue(history_valid([]))
        self.assertFalse(history_valid([{"digest": "bad", "previous": "bad"}]))
