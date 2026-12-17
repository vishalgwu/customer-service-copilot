"""Local deterministic decisions/intents only. No provider calls or agent invocation."""

import hashlib
import json
import sqlite3
import uuid
from dataclasses import asdict, dataclass

from .ingest import now


@dataclass(frozen=True)
class Evidence:
    tenant: str
    payment_id: str
    amount_minor: int | None = None
    currency: str | None = None
    ownership_verified: bool | None = None
    payment_status: str | None = None
    prior_refunds_known: bool | None = None
    fraud_suspected: bool | None = None
    status_conflict: bool | None = None
    settled_minor: int | None = None
    refunded_minor: int | None = None
    reserved_minor: int | None = None
    related_exposure_minor: int | None = None
    policy_reviewed: bool = False
    policy_version: str | None = None
    source_version: str = "unknown"


def route(evidence: Evidence, threshold: int = 5000) -> dict:
    """Exposure = prior related refunds/reservations plus this candidate, in USD.

    Upstream trusted evidence must cover related cases, not only this request.
    The public invoice connector cannot provide that coverage and always escalates.
    """
    if type(threshold) is not int or threshold < 0:
        raise ValueError("invalid_threshold")
    reasons = []
    values = (
        evidence.amount_minor,
        evidence.settled_minor,
        evidence.refunded_minor,
        evidence.reserved_minor,
        evidence.related_exposure_minor,
    )
    amounts_valid = all(type(v) is int and v >= 0 for v in values)
    if not amounts_valid or evidence.amount_minor == 0:
        reasons.append("unknown_or_invalid_amounts")
    if evidence.currency != "USD":
        reasons.append("unsupported_or_unknown_currency")
    if evidence.ownership_verified is not True:
        reasons.append("ownership_unresolved")
    if evidence.payment_status != "settled":
        reasons.append("not_verified_settled")
    if evidence.prior_refunds_known is not True:
        reasons.append("prior_refunds_uncertain")
    if evidence.fraud_suspected is not False or evidence.status_conflict is not False:
        reasons.append("risk_unknown_or_flagged")
    if amounts_valid:
        if evidence.amount_minor + evidence.related_exposure_minor > threshold:
            reasons.append("cumulative_threshold_exceeded")
        if (
            evidence.refunded_minor + evidence.reserved_minor + evidence.amount_minor
            > evidence.settled_minor
        ):
            reasons.append("settled_balance_exceeded")
    if evidence.policy_reviewed is not True or not evidence.policy_version:
        reasons.append("applicable_reviewed_policy_missing")
    return {
        "route": "human_queue" if reasons else "investigation_eligible",
        "reasons": reasons,
        "threshold_minor": threshold,
        "agent_invoked": False,
        "human_refund_approval_required": True,
        "money_moved": False,
    }


class DecisionStore:
    def __init__(self, path: str):
        self.db = sqlite3.connect(path, timeout=10)
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS customers(uuid TEXT PRIMARY KEY, tenant TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS intents(
          intent TEXT PRIMARY KEY, business_key TEXT UNIQUE NOT NULL,
          tenant TEXT NOT NULL, payment TEXT NOT NULL, amount INTEGER NOT NULL,
          args TEXT NOT NULL, decision TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS audit(
          seq INTEGER PRIMARY KEY, event TEXT NOT NULL, previous TEXT NOT NULL, digest TEXT NOT NULL);
        CREATE TRIGGER IF NOT EXISTS audit_no_update BEFORE UPDATE ON audit
          BEGIN SELECT RAISE(ABORT,'append_only'); END;
        CREATE TRIGGER IF NOT EXISTS audit_no_delete BEFORE DELETE ON audit
          BEGIN SELECT RAISE(ABORT,'append_only'); END;
        """)

    def customer(self, tenant: str, customer_uuid: str | None = None) -> str:
        """Explicit local provisioning only; never infer identities from public rows."""
        if not tenant or len(tenant) > 100:
            raise ValueError("invalid_tenant")
        identifier = (
            str(uuid.UUID(customer_uuid)) if customer_uuid else str(uuid.uuid4())
        )
        with self.db:
            self.db.execute(
                "INSERT OR IGNORE INTO customers VALUES(?,?)", (identifier, tenant)
            )
            owner = self.db.execute(
                "SELECT tenant FROM customers WHERE uuid=?", (identifier,)
            ).fetchone()[0]
            if owner != tenant:
                raise ValueError("tenant_ownership_mismatch")
        return identifier

    def _audit(self, event: dict) -> None:
        previous = self.db.execute(
            "SELECT digest FROM audit ORDER BY seq DESC LIMIT 1"
        ).fetchone()
        previous = previous[0] if previous else "0" * 64
        payload = json.dumps(event, sort_keys=True, separators=(",", ":"))
        digest = hashlib.sha256((previous + payload).encode()).hexdigest()
        self.db.execute(
            "INSERT INTO audit(event,previous,digest) VALUES(?,?,?)",
            (payload, previous, digest),
        )

    def intent(self, intent_id: str, business_key: str, evidence: Evidence) -> dict:
        """Internal trusted boundary. Business key identifies the logical refund reason.

        Untrusted callers must not set evidence or business keys in a future API.
        Eligible intents reserve balance; no refunds are executed in this slice.
        """
        intent_id = str(uuid.UUID(intent_id))
        if not all(
            isinstance(v, str) and 0 < len(v) <= 200
            for v in (
                business_key,
                evidence.tenant,
                evidence.payment_id,
                evidence.source_version,
            )
        ):
            raise ValueError("invalid_intent_identity")
        args = json.dumps(
            {
                k: getattr(evidence, k)
                for k in ("tenant", "payment_id", "amount_minor", "currency")
            },
            sort_keys=True,
        )
        scope = hashlib.sha256(
            json.dumps([evidence.tenant, evidence.payment_id, business_key]).encode()
        ).hexdigest()
        self.db.execute("BEGIN IMMEDIATE")
        try:
            existing = self.db.execute(
                "SELECT intent,args,decision FROM intents WHERE intent=? OR business_key=?",
                (intent_id, scope),
            ).fetchall()
            if existing:
                if len(existing) != 1 or existing[0][1] != args:
                    raise ValueError("changed_intent_arguments")
                result = json.loads(existing[0][2])
                result["replayed"] = True
            else:
                reserved = self.db.execute(
                    "SELECT coalesce(sum(amount),0) FROM intents WHERE tenant=? AND payment=? AND json_extract(decision,'$.route')='investigation_eligible'",
                    (evidence.tenant, evidence.payment_id),
                ).fetchone()[0]
                values = asdict(evidence)
                if type(evidence.reserved_minor) is int:
                    values["reserved_minor"] = max(evidence.reserved_minor, reserved)
                if type(evidence.related_exposure_minor) is int:
                    values["related_exposure_minor"] = max(
                        evidence.related_exposure_minor, reserved
                    )
                result = route(Evidence(**values))
                result.update(
                    intent_id=intent_id,
                    provider_idempotency_key="local-intent-" + intent_id,
                    replayed=False,
                )
                self.db.execute(
                    "INSERT INTO intents VALUES(?,?,?,?,?,?,?)",
                    (
                        intent_id,
                        scope,
                        evidence.tenant,
                        evidence.payment_id,
                        evidence.amount_minor
                        if type(evidence.amount_minor) is int
                        else 0,
                        args,
                        json.dumps(result),
                    ),
                )
            self._audit(
                {
                    "at": now(),
                    "attempt_id": str(uuid.uuid4()),
                    "intent_id": result["intent_id"],
                    "actor": "local_decision_service",
                    "old_state": "recorded" if result["replayed"] else None,
                    "new_state": result["route"],
                    "tenant": evidence.tenant,
                    "payment_ref_hash": hashlib.sha256(
                        evidence.payment_id.encode()
                    ).hexdigest(),
                    "amount_minor": evidence.amount_minor,
                    "currency": evidence.currency,
                    "policy_version": evidence.policy_version,
                    "source_version": evidence.source_version,
                    "reasons": result["reasons"],
                    "schema_version": 1,
                }
            )
            self.db.commit()
            return result
        except Exception:
            self.db.rollback()
            raise

    def verify_audit(self) -> bool:
        previous = "0" * 64
        for event, prior, digest in self.db.execute(
            "SELECT event,previous,digest FROM audit ORDER BY seq"
        ):
            if (
                prior != previous
                or hashlib.sha256((previous + event).encode()).hexdigest() != digest
            ):
                return False
            previous = digest
        return True

    def close(self):
        self.db.close()
