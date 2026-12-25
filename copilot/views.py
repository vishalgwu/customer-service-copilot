"""Escaped read-only presentation over registered local source records."""

import html
from urllib.parse import parse_qs


def esc(value):
    return html.escape("Unknown" if value is None else str(value), quote=True)


STYLE = """<style>body{font:16px/1.6 system-ui;max-width:1150px;margin:auto;padding:24px;background:#f4f6fa;color:#17243b}h1,h2{line-height:1.2}nav{display:flex;gap:20px;margin:18px 0}a{color:#1556a0}section,article,details{background:white;border:1px solid #ccd5e0;border-radius:10px;padding:20px;margin:16px 0}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(270px,1fr));gap:16px}table{border-collapse:collapse;width:100%;background:white}th,td{padding:12px;text-align:left;border-bottom:1px solid #dce2ea;overflow-wrap:anywhere}pre{white-space:pre-wrap;overflow-wrap:anywhere;font-size:13px}.notice{border-left:5px solid #a36700;padding:12px;background:#fff5da}.scroll{overflow:auto}summary{cursor:pointer;font-weight:600}small{color:#45546b}</style>"""


def table(headers, rows):
    return (
        '<div class="scroll"><table><thead><tr>'
        + "".join('<th scope="col">' + esc(h) + "</th>" for h in headers)
        + "</tr></thead><tbody>"
        + "".join(
            "<tr>" + "".join("<td>" + esc(v) + "</td>" for v in row) + "</tr>"
            for row in rows
        )
        + "</tbody></table></div>"
    )


def quality_view():
    from .quality import report

    d = report()
    body = '<h2>Source health</h2><p class="notice">Retrieval freshness is not financial clearance. Threshold: proposed 24 hours, not an SLA.</p><div class="grid">'
    for s in d["sources"]:
        body += f'<article><h3><a href="/source/{s["source"]}">{esc(s["source"].upper())}</a></h3><p>{esc(s["grain"])}</p><strong>{s["sampled_rows"]} stored rows visible (cap 25)</strong><p>Status: {esc(s["freshness"].replace("_", " "))}</p><p>Retrieved: {esc(s["last_successful_retrieval"])}<br>Age: {esc(s["age_hours"])} hours<br>Record dates: {esc(s["report_dates"])}</p>'
        if s["historical_by_design"]:
            body += "<p>Historical by design; recent retrieval does not update invoice dates.</p>"
        body += (
            table(
                ["Field", "Missing/null", "Rows checked"],
                [
                    (k, v["missing_or_null"], v["denominator"])
                    for k, v in s["fields"].items()
                ],
            )
            + "</article>"
        )
    body += "</div><h2>Recorded ingestion attempts</h2><p>Missing history is unknown, not zero failures. Simulated legacy attempts are not live failure metrics.</p>"
    body += table(
        ["Source", "Time UTC", "Mode", "Category"],
        [
            ("CFPB", r["at"], r["mode"], r["category"])
            for r in d["cfpb_attempts"].get("runs", [])
        ]
        + [
            (r["source"], r["at"], r["mode"], r["category"])
            for r in d["new_ingestion_history"]["events"]
        ],
    )
    body += '<h2>Policy reference — not adopted business policy</h2><p><a href="/policy">Draft review and complete source context</a></p>'
    body += " ".join(
        f'<a href="/policy#page-{i}">Source page {i}</a>' for i in range(1, 6)
    )
    try:
        from .review import status

        review = status()
        body += f"<p>Source citations validated; {len(review['blockers'])} human review blockers. Rules disabled.</p>"
    except (ValueError, KeyError, OSError, TypeError):
        body += "<p>Source citations broken/unverified. Rules disabled.</p>"
    return body


def source_view(path, query):
    from .workspace import SOURCES, records

    parts = path.strip("/").split("/")
    if len(parts) not in (2, 3) or parts[0] != "source" or parts[1] not in SOURCES:
        raise ValueError("not_found")
    source = parts[1]
    rows = sorted(records(source), key=lambda r: r[0])
    q = parse_qs(query, keep_blank_values=True)
    if set(q) - {"page"} or any(len(v) != 1 for v in q.values()):
        raise ValueError("invalid_query")
    raw = q.get("page", ["1"])[0]
    if not raw.isascii() or not raw.isdigit() or len(raw) > 4:
        raise ValueError("invalid_page")
    page = int(raw)
    if not 1 <= page <= 100:
        raise ValueError("invalid_page")
    columns = {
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
    }[source]
    body = f'<h2>{source.upper()} source explorer</h2><p><a href="/quality">Back to quality</a> · <a href="/source/{source}">Source list</a></p>'
    body += (
        '<p class="notice">'
        + {
            "cfpb": "Public complaint metadata; complaint ID is not a customer UUID. No verified payer identity.",
            "uci": "Historical GBP invoice lines. line_value_minor is pence, NOT captured payment or refund amount; cancellation marker is NOT proof of refund.",
            "treasury": "Aggregate statistics in rounded USD MILLIONS. Daily, MTD and FYTD are distinct measures; not customer cases.",
        }[source]
        + "</p>"
    )
    if len(parts) == 3:
        if not parts[2].isascii() or not parts[2].isdigit() or len(parts[2]) > 4:
            raise ValueError("invalid_record")
        index = int(parts[2])
        if index >= len(rows):
            raise ValueError("not_found")
        row = rows[index][1]
        body += table(
            ["Source field", "Observed value"],
            [
                (k, row.get(k))
                for k in columns
                + ("source", "schema_version", "fetched_at", "as_of", "source_version")
            ],
        )
        body += (
            "<h3>Evidence availability</h3><p>Structural fields above are observed, not authenticated. "
            + (
                "Merchant ownership/policy eligibility: NOT APPLICABLE to aggregate statistics."
                if source == "treasury"
                else "Ownership, settlement, requested refund, prior refunds/reservations and risk: UNKNOWN or unsupported. Policy applicability: UNKNOWN."
            )
            + '</p><p><a href="/policy">General IKEA policy reference (not associated with this record)</a></p>'
        )
    else:
        selected = rows[(page - 1) * 5 : page * 5]
        if not selected:
            body += "<p>No records on this page. Run the documented source CLI only if ingestion is intended.</p>"
        body += (
            '<div class="scroll"><table><tr><th>Detail</th>'
            + "".join("<th>" + esc(c) + "</th>" for c in columns)
            + "</tr>"
        )
        for offset, (_, row) in enumerate(selected, start=(page - 1) * 5):
            body += (
                f'<tr><td><a href="/source/{source}/{offset}">Record {offset}</a></td>'
                + "".join("<td>" + esc(row.get(c)) + "</td>" for c in columns)
                + "</tr>"
            )
        body += "</table></div>"
        if page > 1:
            body += f'<a href="/source/{source}?page={page - 1}">Previous</a> '
        if page * 5 < len(rows):
            body += f'<a href="/source/{source}?page={page + 1}">Next</a>'
    return body
