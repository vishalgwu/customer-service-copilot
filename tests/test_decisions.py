"""Tiny boundary unit inputs, not a downloaded or synthetic demonstration dataset."""

import unittest
import uuid
from dataclasses import replace

from copilot.decisions import DecisionStore, Evidence, route


def complete():
    return Evidence(
        "test-tenant",
        "test-payment",
        2500,
        "USD",
        True,
        "settled",
        True,
        False,
        False,
        10000,
        0,
        0,
        0,
        True,
        "test-policy-v1",
    )


class DecisionTests(unittest.TestCase):
    def test_boundaries_and_missing(self):
        self.assertEqual(route(complete())["route"], "investigation_eligible")
        self.assertEqual(
            route(replace(complete(), amount_minor=5000))["route"],
            "investigation_eligible",
        )
        for change in (
            {"amount_minor": 5001},
            {"currency": "GBP"},
            {"ownership_verified": None},
            {"payment_status": None},
            {"prior_refunds_known": None},
            {"fraud_suspected": True},
            {"policy_reviewed": False},
            {"related_exposure_minor": 3000},
            {"settled_minor": 2000},
        ):
            self.assertEqual(
                route(replace(complete(), **change))["route"], "human_queue"
            )

    def test_intents_identity_audit(self):
        store = DecisionStore(":memory:")
        identifier = store.customer("a")
        self.assertEqual(store.customer("a", identifier), identifier)
        with self.assertRaises(ValueError):
            store.customer("b", identifier)
        intent = str(uuid.uuid4())
        first = store.intent(intent, "reason1", complete())
        replay = store.intent(str(uuid.uuid4()), "reason1", complete())
        self.assertEqual(first["intent_id"], replay["intent_id"])
        with self.assertRaises(ValueError):
            store.intent(intent, "reason1", replace(complete(), amount_minor=2600))
        self.assertEqual(
            store.intent(
                str(uuid.uuid4()), "reason2", replace(complete(), amount_minor=3000)
            )["route"],
            "human_queue",
        )
        self.assertEqual(
            store.intent(
                str(uuid.uuid4()), "reason1", replace(complete(), payment_id="other")
            )["route"],
            "investigation_eligible",
        )
        self.assertTrue(store.verify_audit())
        with self.assertRaises(Exception):
            store.db.execute("DELETE FROM audit")
        store.close()
