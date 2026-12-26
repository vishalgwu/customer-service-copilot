"""Versioned operator-requested local evidence revalidation; never provider writes."""

import json
import sqlite3
import time
from pathlib import Path

from .checkpoints import outcomes
from .ingest import now
from .investigation import digest, inputs, saved

PATH = (
    Path(__file__).resolve().parent.parent / "runtime/investigations/revisions.sqlite3"
)
DEPENDENTS = {
    "recorded_public_evidence": ("source_grain", "public_brief"),
    "source_grain": ("public_brief",),
    "ownership_binding": ("public_brief",),
    "merchant_payment_refunds_risk": ("public_brief",),
    "refund_request": ("public_brief",),
    "applicable_policy": ("public_brief",),
    "public_brief": (),
}
RETRYABLE = {
    "recorded_public_evidence",
    "source_grain",
    "public_brief",
    "ownership_binding",
    "merchant_payment_refunds_risk",
}


def dbopen(path=PATH):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path, timeout=10)
    db.execute(
        "CREATE TABLE IF NOT EXISTS revisions(run TEXT,revision INTEGER,body TEXT,hash TEXT,PRIMARY KEY(run,revision))"
    )
    return db


def verify(body, hashed):
    if (
        digest(body) != hashed
        or body.get("schema") != 1
        or body.get("collector") != "local-snapshot-v1"
    ):
        raise ValueError("revision_integrity_or_version_invalid")
    return body


def latest(db, report):
    row = db.execute(
        "SELECT body,hash FROM revisions WHERE run=? ORDER BY revision DESC LIMIT 1",
        (report["run_id"],),
    ).fetchone()
    if row:
        return verify(json.loads(row[0]), row[1])
    return dict(
        schema=1,
        collector="local-snapshot-v1",
        run_id=report["run_id"],
        revision=0,
        parent_hash=None,
        engine=report["engine_version"],
        input_hash=report["input_hash"],
        at=now(),
        reason="initialize_from_verified_recorded_inputs",
        steps={
            k: dict(
                state=s,
                outcome=p,
                input_hash=report["input_hash"],
                attempts=0,
                last_attempt=0,
                requests=[],
            )
            for k, (s, p) in outcomes(report).items()
        },
    )


def change(run_id, checkpoint, action, request_id=None, path=PATH):
    report = saved(run_id)["report"]
    if checkpoint not in DEPENDENTS or action not in ("invalidate", "reattempt"):
        raise ValueError("invalid_operation")
    db = dbopen(path)
    try:
        db.execute("BEGIN IMMEDIATE")
        previous = latest(db, report)
        if action == "reattempt" and checkpoint not in RETRYABLE:
            raise ValueError("requires_input_or_human_review_not_retry")
        if action == "reattempt" and (not request_id or len(request_id) > 100):
            raise ValueError("request_id_required")
        step = previous["steps"][checkpoint]
        if request_id and request_id in step["requests"]:
            db.rollback()
            return previous
        current = json.loads(json.dumps(previous))
        current.update(
            revision=previous["revision"] + 1,
            parent_hash=digest(previous),
            at=now(),
            reason="operator_requested_" + action,
        )
        if action == "invalidate":
            affected = {checkpoint}
            pending = [checkpoint]
            while pending:
                for child in DEPENDENTS[pending.pop()]:
                    if child not in affected:
                        affected.add(child)
                        pending.append(child)
            for name in affected:
                current["steps"][name]["state"] = "invalidated"
                current["steps"][name]["invalidation_reason"] = (
                    "operator_requested_revalidation_not_external_change"
                )
        else:
            if step["attempts"] >= 3 or time.time() - step["last_attempt"] < 1:
                raise ValueError("attempt_cap_or_cooldown")
            # Revalidation only reads same registered local public record. Never calls merchant API.
            if (
                digest(inputs(report["source"], report["record_reference"]))
                != report["input_hash"]
            ):
                raise ValueError("source_changed_create_new_run")
            if checkpoint == "public_brief" and any(
                v["state"] == "invalidated"
                for k, v in previous["steps"].items()
                if k != "public_brief"
            ):
                raise ValueError("dependencies_invalidated")
            state, payload = outcomes(report)[checkpoint]
            current["steps"][checkpoint].update(
                state=state,
                outcome=payload,
                attempts=step["attempts"] + 1,
                last_attempt=time.time(),
                requests=step["requests"] + [request_id],
            )
            current["steps"][checkpoint]["provider_request_made"] = False
        db.execute(
            "INSERT INTO revisions VALUES(?,?,?,?)",
            (run_id, current["revision"], json.dumps(current), digest(current)),
        )
        db.commit()
        return current
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def history(run_id, path=PATH):
    if not Path(path).exists():
        return []
    db = sqlite3.connect(Path(path).resolve().as_uri() + "?mode=ro", uri=True)
    try:
        return [
            verify(json.loads(body), hashed)
            for body, hashed in db.execute(
                "SELECT body,hash FROM revisions WHERE run=? ORDER BY revision LIMIT 50",
                (run_id,),
            )
        ]
    finally:
        db.close()
