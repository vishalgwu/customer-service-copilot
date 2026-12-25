"""Loopback-only GET/HEAD workspace. No ingestion, decisions or writes on view."""

import argparse
import html
import json
import sqlite3
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from .policy import pages_from, validate

ROOT = Path(__file__).resolve().parent.parent
SOURCES = {
    "cfpb": ("runtime/cfpb.sqlite3", "complaints", "source_id"),
    "uci": ("runtime/retail.sqlite3", "retail_rows", "source_row"),
    "treasury": ("runtime/treasury/aggregates.sqlite3", "aggregates", "identity"),
}


def records(source):
    path, table, key = SOURCES[source]
    path = ROOT / path
    if not path.exists():
        return []
    db = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)
    try:
        return [
            (r[0], json.loads(r[1]))
            for r in db.execute(f"SELECT {key},payload FROM {table} LIMIT 25")
        ]
    finally:
        db.close()


def render(target):
    url = urlsplit(target)
    from .views import STYLE, quality_view, source_view

    if url.path.startswith("/source/"):
        return (
            STYLE
            + "<h1>Customer Care — read-only sources</h1>"
            + source_view(url.path, url.query)
        )
    if url.path not in ("/", "/policy", "/quality"):
        raise ValueError("not_found")
    body = '<h1>Customer Service Copilot — read-only review</h1><p>Local prototype; no enterprise authentication. No payment actions. Presence is not verification.</p><nav><a href="/">Sources</a> | <a href="/policy">Policy review</a></nav>'
    body += '<nav><a href="/quality">Evidence quality</a></nav>'
    body = STYLE + body
    if url.path == "/quality":
        return body + quality_view()
        from .quality import report

        body += (
            "<h2>Evidence quality — observations, not eligibility</h2><pre>"
            + html.escape(json.dumps(report(), indent=2))
            + "</pre>"
        )
        try:
            from .review import status as review_status

            review = review_status()
            body += (
                "<h2>Policy citation validation / review</h2><pre>"
                + html.escape(json.dumps(review, indent=2))
                + "</pre>"
            )
            for page in range(1, 6):
                body += (
                    f'<a href="/policy#page-{page}">Verified policy page {page}</a> '
                )
        except (ValueError, KeyError, OSError, TypeError):
            body += "<p>Policy citations broken or unverified; review UNKNOWN.</p>"
        return body
    if url.path == "/policy":
        manifest = json.loads(
            (ROOT / "runtime/sources/ikea-policy.manifest.json").read_text()
        )
        package = json.loads((ROOT / "runtime/policy/review.json").read_text())
        pages = pages_from(
            ROOT / "runtime/sources/ikea-au-policy.pdf", manifest["sha256"]
        )
        validate(package, pages, manifest["sha256"])
        from .review import status as review_status

        body += (
            "<h2>Human review required — rules disabled</h2><pre>"
            + html.escape(json.dumps(review_status(), indent=2))
            + "</pre>"
        )
        body += "<h2>Draft / disabled / applicability UNKNOWN / effective date UNKNOWN</h2><p>All page context is supplied to preserve exceptions and cross-page continuations; interpretations are not complete legal rules.</p>"
        for i, page in enumerate(pages, 1):
            body += (
                "<details id="
                + '"page-'
                + str(i)
                + '">'
                + f"<summary>Original extracted page {i} — full clauses and qualifiers</summary><p>{html.escape(page)}</p></details>"
            )
        for rule in package["candidates"]:
            body += (
                "<p>"
                + html.escape(rule["id"])
                + " — page "
                + str(rule["page"])
                + "; full-document qualifier review required.</p>"
            )
        return body
    query = parse_qs(url.query)
    selected = query.get("source", [None])[0]
    if selected is not None and selected not in SOURCES:
        raise ValueError("not_found")
    for source in [selected] if selected else SOURCES:
        rows = records(source)
        body += f"<h2>{source} — {len(rows)} visible source records (cap 25)</h2>"
        if not rows:
            body += "<p>Empty: use the documented source ingestion CLI. Viewing creates no database.</p>"
        for index, (identifier, row) in enumerate(rows):
            if query.get("row") and str(index) != query["row"][0]:
                continue
            safe = {
                k: v
                for k, v in row.items()
                if k not in ("company", "invoice_reference", "source_customer_present")
            }
            body += f'<details><summary><a href="/?source={source}&row={index}">{source} record {index}</a></summary><pre>{html.escape(json.dumps(safe, indent=2))}</pre></details>'
        body += "<p>Source metadata: available locally, not necessarily fresh. Policy applicability UNKNOWN. No customer linkage.</p>"
        body += "<p>Publisher evidence MISSING: receipt, purchase date, condition/category, original payment method, return evidence. Application evidence MISSING/UNKNOWN: authenticated ownership, settled payment, requested refund amount/currency, prior refunds/reservations, risk clearance, reviewed applicable policy. Treasury: customer policy assessment NOT APPLICABLE (aggregate statistics). UCI line value is NOT captured/refund amount.</p>"
    return body


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        try:
            content = render(self.path)
            status = 200
        except (ValueError, KeyError, OSError, sqlite3.Error):
            content, status = (
                "Unavailable or invalid route/source; run documented ingestion locally.",
                404,
            )
        data = (
            '<!doctype html><meta charset="utf-8"><title>Read-only Copilot</title>'
            + content
        ).encode()
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; frame-ancestors 'none'",
        )
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    do_HEAD = do_GET

    def denied(self):
        self.send_error(405, "Read-only")

    do_POST = do_PUT = do_PATCH = do_DELETE = do_OPTIONS = denied

    def log_message(self, *args):
        pass


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    print(f"http://127.0.0.1:{args.port} — stop with Ctrl+C", flush=True)
    ThreadingHTTPServer(("127.0.0.1", args.port), Handler).serve_forever()


if __name__ == "__main__":
    main()
