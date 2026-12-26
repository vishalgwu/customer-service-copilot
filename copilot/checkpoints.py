"""Durable public-analysis checkpoints. No provider dispatch or financial writes."""

import json
import sqlite3
from pathlib import Path

from .ingest import now

PATH = (
    Path(__file__).resolve().parent.parent
    / "runtime/investigations/checkpoints.sqlite3"
)


def connect(path=PATH):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path, timeout=10)
    db.execute(
        "CREATE TABLE IF NOT EXISTS steps(run TEXT,name TEXT,state TEXT,payload TEXT,hash TEXT,attempts INTEGER,at TEXT,PRIMARY KEY(run,name))"
    )
    return db


def outcomes(report):
    aggregate = report["source"] == "treasury"
    return {
        "recorded_public_evidence": (
            "succeeded",
            {"claims": report["claims"], "input_hash": report["input_hash"]},
        ),
        "source_grain": (
            "blocked" if aggregate else "succeeded",
            {
                "reason": "unsupported_individual_billing_grain"
                if aggregate
                else "public_metadata_not_payment_proof"
            },
        ),
        "ownership_binding": (
            "unavailable",
            {"reason": "authorized_ownership_connector_not_ready"},
        ),
        "merchant_payment_refunds_risk": (
            "unavailable",
            {
                "reason": "authorized_merchant_evidence_not_connected",
                "provider_request_made": False,
            },
        ),
        "refund_request": (
            "unknown",
            {"reason": "missing_request_input", "amount_inferred": False},
        ),
        "applicable_policy": (
            "blocked",
            {
                "reason": "policy_review_required_and_applicability_unverified",
                "reference_only": True,
            },
        ),
        "public_brief": (
            "succeeded",
            {"status": report["status"], "executable": False},
        ),
    }


def resume(report, path=PATH):
    from .investigation import digest

    if path == PATH:
        from .revalidation import history

        revisions = history(report["run_id"])
        if revisions:
            current = revisions[-1]
            return dict(
                run_id=report["run_id"],
                revision=current["revision"],
                reused_steps=sum(
                    s["state"] != "invalidated" for s in current["steps"].values()
                ),
                invalidated_steps=[
                    k
                    for k, v in current["steps"].items()
                    if v["state"] == "invalidated"
                ],
                status="explicit_reattempt_required",
                financial_writes=False,
            )

    db = connect(path)
    reused = 0
    try:
        # One serialized transaction: interruptions roll back, concurrent resumes cannot duplicate steps.
        db.execute("BEGIN IMMEDIATE")
        for name, (state, payload) in outcomes(report).items():
            hashed = digest(payload)
            old = db.execute(
                "SELECT state,payload,hash,attempts FROM steps WHERE run=? AND name=?",
                (report["run_id"], name),
            ).fetchone()
            if old:
                if (
                    digest(json.loads(old[1])) != old[2]
                    or old[2] != hashed
                    or old[0] != state
                ):
                    raise ValueError("checkpoint_integrity_or_version_mismatch")
                reused += 1
                continue
            db.execute(
                "INSERT INTO steps VALUES(?,?,?,?,?,?,?)",
                (report["run_id"], name, state, json.dumps(payload), hashed, 1, now()),
            )
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
    return dict(
        run_id=report["run_id"],
        reused_steps=reused,
        checkpoint_count=7,
        status="unsupported_grain"
        if report["source"] == "treasury"
        else "needs_authorized_evidence",
        financial_writes=False,
    )


def status(run_id, path=PATH):
    from .investigation import digest, saved

    report = saved(run_id)["report"]
    if not Path(path).exists():
        return {"status": "not_recorded", "steps": []}
    db = sqlite3.connect(Path(path).resolve().as_uri() + "?mode=ro", uri=True)
    try:
        rows = db.execute(
            "SELECT name,state,payload,hash,attempts,at FROM steps WHERE run=? ORDER BY name",
            (run_id,),
        ).fetchall()
        result = []
        expected = outcomes(report)
        for name, state, payload, hashed, attempts, at in rows:
            value = json.loads(payload)
            if (
                name not in expected
                or digest(value) != hashed
                or (state, value) != expected[name]
            ):
                raise ValueError("checkpoint_corrupt")
            result.append(
                dict(
                    step=name,
                    state=state,
                    outcome=value.get("reason", value.get("status", "recorded")),
                    attempts=attempts,
                    at=at,
                )
            )
        return dict(
            status="needs_authorized_evidence",
            steps=result,
            completed=sum(r["state"] == "succeeded" for r in result),
            total=len(result),
        )
    finally:
        db.close()
