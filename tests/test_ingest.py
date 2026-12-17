import json
import tempfile
import unittest
from urllib.error import HTTPError, URLError

from copilot.ingest import Client, Store, Unavailable, normalize


def record(identifier="123"):
    return dict(
        complaint_id=identifier,
        product="Synthetic product",
        timely="Future category",
        date_received="2026-01-01T00:00:00.000Z",
        zip_code="EXCLUDED",
    )


def envelope(rows):
    return dict(
        hits=dict(hits=[dict(_source=r) for r in rows]),
        _meta=dict(last_updated="2026-01-01T00:00:00Z", is_data_stale=False),
    )


class IngestTests(unittest.TestCase):
    def test_normalization(self):
        result = normalize(record(), "now", "then")
        self.assertNotIn("zip_code", result)
        self.assertNotIn("customer_uuid", result)
        self.assertEqual(result["timely"], "Future category")
        self.assertIsNone(result["company"])
        for change in (
            {"complaint_id": None},
            {"product": []},
            {"date_received": "bad"},
            {"issue": "x" * 1025},
        ):
            with self.subTest(change=change), self.assertRaises(ValueError):
                normalize(dict(record(), **change), "now", "then")

    def test_pagination_cap(self):
        urls = []

        def transport(url, timeout):
            urls.append(url)
            return envelope([record(str(len(urls)))])

        client = Client(transport, sleep=lambda _: None)
        self.assertEqual(len(client.fetch(limit=2, page_size=1)["records"]), 2)
        self.assertEqual(len(urls), 2)
        self.assertIn("frm=1", urls[1])
        with self.assertRaises(ValueError):
            client.fetch(limit=101)

    def test_retry_limits_and_retry_after(self):
        calls, sleeps = [], []

        def transport(url, timeout):
            calls.append(1)
            raise HTTPError(url, 429, "private", {"Retry-After": "1"}, None)

        with self.assertRaises(Unavailable):
            Client(transport, sleeps.append, lambda: 0).fetch()
        self.assertEqual(len(calls), 3)
        self.assertEqual(sleeps, [1, 1])
        calls.clear()

        def rejected(url, timeout):
            calls.append(1)
            raise HTTPError(url, 400, "private", {}, None)

        with self.assertRaises(Unavailable):
            Client(rejected).fetch()
        self.assertEqual(len(calls), 1)

    def test_dedup_and_fallback(self):
        with tempfile.TemporaryDirectory() as directory:
            store = Store(directory + "/test.db")
            good = Client(
                lambda *_: envelope([record(), record()]), sleep=lambda _: None
            )
            bad = Client(
                lambda *_: (_ for _ in ()).throw(URLError("private")),
                sleep=lambda _: None,
            )
            query = dict(limit=2)
            live = store.ingest(good, **query)
            live = store.ingest(good, **query)
            self.assertEqual(store.status()["stored_records"], 1)
            fallback = store.ingest(bad, **query)
            self.assertEqual(fallback["mode"], "stale_cache")
            self.assertTrue(fallback["stale"])
            self.assertEqual(fallback["fetched_at"], live["fetched_at"])
            self.assertEqual(store.ingest(bad, limit=1)["mode"], "unavailable")
            store.db.execute("UPDATE snapshots SET payload='broken'")
            store.db.commit()
            self.assertEqual(store.ingest(bad, **query)["reason"], "corrupt_cache")
            store.close()

    def test_quarantine_preserves_good_snapshot(self):
        store = Store(":memory:")
        good = Client(lambda *_: envelope([record()]))
        store.ingest(good, limit=1)
        malformed = Client(
            lambda *_: envelope([dict(record(), date_received="private bad date")])
        )
        result = store.ingest(malformed, limit=1)
        self.assertEqual(result["mode"], "stale_cache")
        self.assertEqual(result["reason"], "quarantined_records_1")
        self.assertNotIn("private", json.dumps(result))
        store.close()

    def test_invalid_envelope_and_source_staleness(self):
        with self.assertRaises(Unavailable):
            Client(lambda *_: {"hits": None}).fetch(limit=1)
        data = envelope([record()])
        data["_meta"]["is_data_stale"] = True
        self.assertTrue(Client(lambda *_: data).fetch(limit=1)["stale"])

    def test_query_scoped_cache_and_inspection(self):
        store = Store(":memory:")
        good = Client(lambda *_: envelope([record()]))
        store.ingest(good, limit=1, company="Synthetic A")
        from copilot.ingest import simulated_failure

        bad = Client(transport=simulated_failure)
        self.assertEqual(
            store.ingest(bad, limit=1, company="Synthetic B")["mode"], "unavailable"
        )
        cached = store.ingest(bad, limit=1, company="Synthetic A")
        self.assertEqual(cached["mode"], "stale_cache")
        self.assertTrue(cached["stale"])
        self.assertEqual(store.records(1, "123")[0]["source_record_id"], "123")
        self.assertEqual(store.records(1, "999"), [])
        with self.assertRaises(ValueError):
            store.records(101)
        store.db.execute(
            "UPDATE snapshots SET payload=?",
            (
                json.dumps(
                    {
                        "schema_version": 1,
                        "source": "cfpb",
                        "fetched_at": "bad",
                        "as_of": None,
                        "records": [],
                    }
                ),
            ),
        )
        store.db.commit()
        self.assertEqual(
            store.ingest(bad, limit=1, company="Synthetic A")["reason"], "corrupt_cache"
        )
        store.close()

    def test_malformed_response_not_retried(self):
        calls = []

        def broken(*_):
            calls.append(1)
            raise ValueError("private response")

        with self.assertRaises(Unavailable):
            Client(broken).fetch(limit=1)
        self.assertEqual(len(calls), 1)


if __name__ == "__main__":
    unittest.main()
