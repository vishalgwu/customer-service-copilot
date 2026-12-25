"""Credential-free public evidence view, never private review/auth state."""

import json
from urllib.parse import urlsplit

from .views import STYLE, table


def render_preview(target):
    from .workspace import ROOT, records

    url = urlsplit(target)
    if url.query or url.path not in (
        "/preview",
        "/preview/cfpb",
        "/preview/uci",
        "/preview/treasury",
        "/preview/policy",
    ):
        raise ValueError("not_found")
    body = (
        STYLE
        + '<h1>Customer Care — public evidence preview</h1><p>No account required. Genuine public snapshots, not private customer cases. No financial actions.</p><nav><a href="/preview">Overview</a><a href="/preview/policy">Policy reference</a><a href="/login">Private workspace login</a></nav>'
    )
    if url.path == "/preview/policy":
        return (
            body
            + '<h2>IKEA Australia policy reference</h2><p>Draft reference, not adopted business policy. Page 1 discusses conditional returns and proof; page 2 concerns mattress exchange; pages 3–4 cover refund method and return evidence. Human authority and applicability remain unverified.</p><a href="https://www.ikea.com/au/en/files/pdf/05/a5/05a5dcce/ikea-australia-return-exchange-and-cancellation-policy-2024-update.pdf">Original publisher PDF</a>'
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
        body += table(fields, [[r.get(k) for k in fields] for r in rows]) + "</section>"
    return body
