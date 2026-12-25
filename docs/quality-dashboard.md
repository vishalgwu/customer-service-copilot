# Read-only evidence-quality dashboard

Run `python -m copilot.workspace --port 8767`, open http://127.0.0.1:8767/quality. GET/HEAD only; viewing reads existing SQLite files/manifests and never ingests or creates records. Source namespaces remain separate. Policy page links resolve to actual validated page anchors; invalid source hash/spans show broken/unverified status. Review remains disabled with 20 human authority blockers.

Cards report bounded sampled rows (cap25), namespace/grain, actual retrieval provenance, report-date range, timezone-aware retrieval age and per-field missing/null counts with denominators. A proposed 24-hour retrieval threshold is a display default, not a business SLA. Missing/invalid/naive/future timestamps are unknown. Historical UCI remains historical regardless of recent retrieval. Treasury totals are rounded millions, never merchant cases. Structural presence is not authenticated ownership, settlement or policy applicability.

Existing CFPB run history is displayed with sanitized categories; simulated attempts are not live failure metrics. Treasury journaling begins only with this implementation's actual CLI fetches; no older failures are invented/backfilled. UCI/policy prior attempt history is not recorded. New journal is local, capped200events, single-writer atomic replace, not immutable; malformed rows are flagged unknown. It logs allowlisted categories only, no raw queries/payloads/keys. Retry count is unknown rather than guessed. Simulated Treasury failures are not journaled as live failures. Successful stale fallback is not a new successful live retrieval; last successful source manifest remains unchanged.

Refresh explicitly in terminal, never via page view:

```powershell
python -m copilot.treasury fetch --limit 5
python -m copilot fetch --limit 2 --page-size 2
python -m copilot.review status
```

No synthetic cases/events, customer joins, invented coverage targets or payment writes. Current local inventory before refresh: CFPB2, UCI5, Treasury10. Missing merchant evidence remains a connector/authority gap. This is a local quality prototype, not enterprise auth or financial clearance.
