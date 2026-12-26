"""Credential-free public evidence view, never private review/auth state."""

import json
from urllib.parse import urlsplit

from .views import STYLE, esc, table


def render_preview(target):
    from .workspace import ROOT, records

    url = urlsplit(target)
    if url.query or url.path not in (
        "/preview",
        "/preview/cfpb",
        "/preview/uci",
        "/preview/treasury",
        "/preview/policy",
        "/preview/investigations",
    ):
        raise ValueError("not_found")
    body = (
        STYLE
        + '<h1>Customer Care — public evidence preview</h1><p>No account required. Genuine public snapshots, not private customer cases. No financial actions.</p><nav><a href="/preview">Overview</a><a href="/preview/policy">Policy reference</a><a href="/login">Private workspace login</a></nav>'
    )
    body += '<nav><a href="/preview/investigations">Real-source investigation briefs</a></nav>'
    if url.path == "/preview/investigations":
        from .investigation import OUT, saved

        body += "<h2>Recorded deterministic public-source analyses</h2><p>No generated cases. Runs are created explicitly by CLI; viewing only reads verified stored results.</p>"
        if not OUT.exists():
            return body + "<p>No runs yet.</p>"
        for path in sorted(OUT.glob("*.json"))[:20]:
            try:
                package = saved(path.stem)
            except (ValueError, KeyError, OSError, TypeError):
                continue
            report = package["report"]
            from .revalidation import history

            revisions = history(report["run_id"])
            if revisions:
                body += "<h3>Versioned revalidation history</h3>"
                body += table(
                    ["Revision", "Reason", "Recorded at", "Parent hash"],
                    [
                        (r["revision"], r["reason"], r["at"], r["parent_hash"])
                        for r in revisions
                    ],
                )
                body += table(
                    ["Checkpoint", "Current state", "Reattempts"],
                    [
                        (k, v["state"], v["attempts"])
                        for k, v in revisions[-1]["steps"].items()
                    ],
                )
            from .checkpoints import status as checkpoint_status

            checkpoint = checkpoint_status(report["run_id"])
            body += "<h3>Durable evidence gathering — recorded outcomes</h3>"
            body += table(
                ["Gatherer", "State", "Outcome", "Attempts", "Recorded at"],
                [
                    (s["step"], s["state"], s["outcome"], s["attempts"], s["at"])
                    for s in checkpoint["steps"]
                ],
            )
            body += "<p>Recorded-input replay verified during page export/render: exact report equality (observations, gaps and steps). Not a new source fetch or live financial verification.</p>"
            body += table(
                ["Run ID", "Engine", "Input hash", "Report hash"],
                [
                    (
                        report["run_id"],
                        report["engine_version"],
                        report["input_hash"],
                        package["report_hash"],
                    )
                ],
            )
            body += f'<section id="run-{report["run_id"]}"><h3>{esc(report["source"])} record {esc(report["record_reference"])}</h3><p>Created {esc(package["created_at"])} — {esc(report["status"])}</p><p>{esc(report["observation"])}</p>'
            body += table(
                ["Step", "Result"],
                [(s["name"], s["result"]) for s in report["trajectory"]],
            )
            body += table(
                ["Cited field", "Observed value", "Source"],
                [(c["field"], c["value"], c["source_url"]) for c in report["claims"]],
            )
            body += (
                "<p>Missing: "
                + esc(", ".join(report["missing_evidence"]))
                + "</p><p>Refund eligibility unknown/not applicable; no actions or agent. Policy reference not adopted.</p></section>"
            )
            body += "<p>Field citations refer to the recorded source snapshot; fetched_at is local ingestion provenance, not a publisher fact. Requested refund amount remains unknown; USD50 gate not passed. Source endpoint URLs identify origin, not proof the current remote response still matches this historical snapshot.</p>"
        return body
    if url.path == "/preview/policy":
        return (
            body
            + "<h2>IKEA Australia policy reference</h2><p>Publisher PDF URL returned HTTP 404 during the latest audit. Links identify historical page references, not currently available source access. Genuine local PDF is not republished.</p><p>Draft reference, not adopted business policy. Page 1 discusses conditional returns and proof; page 2 concerns mattress exchange; pages 3–4 cover refund method and return evidence. Human authority and applicability remain unverified.</p>"
            + " ".join(
                f'<a href="https://www.ikea.com/au/en/files/pdf/05/a5/05a5dcce/ikea-australia-return-exchange-and-cancellation-policy-2024-update.pdf#page={i}">Publisher page {i}</a>'
                for i in range(1, 6)
            )
        )
    specs = {
        "cfpb": (
            "source_record_id",
            "date_received",
            "product",
            "issue",
            "company_response",
        ),
        "uci": (
            "source_row",
            "invoice_date",
            "line_value_minor",
            "currency",
            "cancellation_marker",
        ),
        "treasury": (
            "record_date",
            "tax_refund_type",
            "tax_refund_today_amt",
            "tax_refund_mtd_amt",
            "tax_refund_fytd_amt",
        ),
    }
    for source, fields in specs.items():
        if url.path != "/preview" and url.path != "/preview/" + source:
            continue
        # Strict source namespaces and source markers; no generic record dump.
        expected = {
            "cfpb": "cfpb",
            "uci": "uci_online_retail_ii",
            "treasury": "treasury_dts_refund_aggregates",
        }[source]
        rows = [r for _, r in records(source) if r.get("source") == expected]
        if source == "uci":
            manifest = ROOT / "runtime/sources/retail.manifest.json"
            if not manifest.exists() or "CC BY" not in json.loads(
                manifest.read_text()
            ).get("rights", ""):
                rows = []
        body += f'<section><h2><a href="/preview/{source}">{source.upper()}</a> — {len(rows)} public rows</h2>'
        body += (
            "<p>"
            + {
                "cfpb": "Public complaint metadata; no payer linkage.",
                "uci": "Historical GBP invoice line pence, not captured/refund amounts.",
                "treasury": "Rounded USD millions: daily / month-to-date / fiscal-year-to-date aggregates, not customer records.",
            }[source]
            + "</p>"
        )
        retrievals = sorted(
            {r["fetched_at"] for r in rows if isinstance(r.get("fetched_at"), str)}
        )
        if source == "treasury":
            try:
                provenance = json.loads(
                    (ROOT / "runtime/treasury/manifest.json").read_text()
                )
                retrievals = [provenance["retrieved_at"]]
            except (ValueError, KeyError, OSError):
                retrievals = []
        body += (
            "<p>Last successful retrieval: "
            + esc(retrievals[-1] if retrievals else None)
            + "; snapshot only, not live status. Treasury timestamp describes the latest fetch, not each historical row.</p>"
        )
        links = {
            "cfpb": "https://cfpb.github.io/api/ccdb/fields.html",
            "uci": "https://archive.ics.uci.edu/dataset/502/online+retail+ii",
            "treasury": "https://fiscaldata.treasury.gov/datasets/daily-treasury-statement/income-tax-refunds-issued/",
        }
        body += f'<p><a href="{links[source]}">Official source and field definitions</a></p>'
        body += table(fields, [[r.get(k) for k in fields] for r in rows])
        body += (
            "<h3>Evidence limitations</h3><p>"
            + (
                "Customer ownership and merchant refund eligibility: not applicable to aggregate statistics."
                if source == "treasury"
                else "Authenticated payer ownership, settled payment, requested refund amount, prior refunds and risk clearance: unavailable. No refund eligibility inferred. Publisher policy applicability unknown."
            )
            + "</p></section>"
        )
    return body
