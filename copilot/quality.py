"""Read-only quality observations; no ingestion or eligibility decisions."""

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def age(value, clock=None):
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            return None
        seconds = ((clock or datetime.now(timezone.utc)) - parsed).total_seconds()
        return round(seconds / 3600, 2) if seconds >= 0 else None
    except (ValueError, TypeError, AttributeError):
        return None


def journal(source, mode):
    """Ingestion-only local event, no raw query/error payloads; bounded, not immutable."""
    from .ingest import now

    path = ROOT / "runtime/quality-events.jsonl"
    event = {
        "at": now(),
        "source": source,
        "mode": mode,
        "category": "validated_success" if mode == "live" else "unavailable",
        "retry_count": None,
    }
    lines = path.read_text().splitlines()[-199:] if path.exists() else []
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    temporary.write_text("\n".join(lines + [json.dumps(event)]) + "\n")
    temporary.replace(path)


def events():
    path = ROOT / "runtime/quality-events.jsonl"
    if not path.exists():
        return {"status": "not_recorded", "events": []}
    result = []
    malformed = 0
    for line in path.read_text()[-100000:].splitlines()[-200:]:
        try:
            row = json.loads(line)
            if row["source"] not in ("treasury",) or row["mode"] not in (
                "live",
                "unavailable",
            ):
                raise ValueError()
            result.append(
                {
                    k: row.get(k)
                    for k in ("at", "source", "mode", "category", "retry_count")
                }
            )
        except (ValueError, KeyError, TypeError):
            malformed += 1
    return {
        "status": "recorded" if not malformed else "partially_invalid_unknown",
        "malformed_lines": malformed,
        "events": result,
    }


def report():
    from .workspace import records

    specs = {
        "cfpb": ("source_record_id", "product", "date_received", "company_response"),
        "uci": (
            "source_row",
            "currency",
            "invoice_date",
            "candidate_refund_minor",
            "ownership_verified",
            "payment_status",
        ),
        "treasury": ("record_date", "tax_refund_type", "tax_refund_today_amt"),
    }
    cards = []
    for source, fields in specs.items():
        rows = [r[1] for r in records(source)]
        timestamps = [r.get("fetched_at") for r in rows if r.get("fetched_at")]
        manifest_status = "row_provenance"
        if source == "treasury":
            try:
                manifest = json.loads(
                    (ROOT / "runtime/treasury/manifest.json").read_text()
                )
                timestamps = [manifest["retrieved_at"]]
                manifest_status = "successful_fetch_manifest_not_each_historical_row"
            except (ValueError, KeyError, OSError):
                timestamps = []
                manifest_status = "missing_or_invalid"
        retrieved = max(timestamps) if timestamps else None
        date_key = {
            "cfpb": "date_received",
            "uci": "invoice_date",
            "treasury": "record_date",
        }[source]
        dates = sorted(r[date_key] for r in rows if isinstance(r.get(date_key), str))
        hours = age(retrieved)
        cards.append(
            dict(
                source=source,
                grain={
                    "cfpb": "complaint metadata",
                    "uci": "historical invoice lines",
                    "treasury": "rounded USD million aggregates",
                }[source],
                sampled_rows=len(rows),
                sample_cap=25,
                last_successful_retrieval=retrieved,
                age_hours=hours,
                proposed_retrieval_threshold_hours=24,
                freshness="unknown"
                if hours is None
                else (
                    "within_proposed_retrieval_threshold"
                    if hours <= 24
                    else "older_than_proposed_retrieval_threshold"
                ),
                report_dates=[dates[0], dates[-1]] if dates else None,
                provenance=manifest_status,
                fields={
                    f: {
                        "denominator": len(rows),
                        "missing_or_null": sum(
                            f not in r or r[f] is None for r in rows
                        ),
                    }
                    for f in fields
                },
                merchant_ownership="not_applicable_aggregate"
                if source == "treasury"
                else "unsupported_not_verified",
                policy_applicability="not_applicable_aggregate"
                if source == "treasury"
                else "unknown",
                historical_by_design=source == "uci",
            )
        )
    failures = {"status": "not_recorded"}
    path = ROOT / "runtime/cfpb.sqlite3"
    if path.exists():
        db = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)
        try:
            rows = db.execute(
                "SELECT at,mode,reason FROM runs ORDER BY id DESC LIMIT 20"
            ).fetchall()
            failures = {
                "status": "existing_run_log",
                "runs": [
                    {
                        "at": a,
                        "mode": m,
                        "category": r
                        if r in ("http_rejected", "read_unavailable", "corrupt_cache")
                        else ("simulated_or_other_sanitized" if r else None),
                    }
                    for a, m, r in rows
                ],
                "simulated_attempts_not_live_metrics": True,
            }
        finally:
            db.close()
    return {
        "sources": cards,
        "cfpb_attempts": failures,
        "new_ingestion_history": events(),
        "trust_warning": "Presence/freshness is not verified financial evidence. No eligibility metrics.",
    }
