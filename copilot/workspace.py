"""Loopback-only GET/HEAD workspace. No ingestion, decisions or writes on view."""

import argparse
import html
import json
import secrets
import sqlite3
import time
from http.cookies import SimpleCookie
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
    attempts = {}

    def registry(self):
        from .auth import Registry

        return Registry()

    def token(self):
        try:
            cookie = SimpleCookie(self.headers.get("Cookie", ""))
            return cookie["session"].value if "session" in cookie else ""
        except Exception:
            return ""

    def host_ok(self):
        return self.headers.get("Host") == f"127.0.0.1:{self.server.server_port}"

    def login_page(self):
        token = secrets.token_urlsafe(32)
        data = f'<h1>Local Customer Care login</h1><p>No default accounts. Local operator must provision an account.</p><form method="post" action="/login"><input type="hidden" name="csrf" value="{token}"><label>Username <input name="username" maxlength="80" autocomplete="username"></label><label>Password <input name="password" type="password" autocomplete="current-password"></label><button>Sign in</button></form>'.encode()
        data += f'<form method="post" action="/logout"><input type="hidden" name="csrf" value="{token}"><button>Log out current session</button></form>'.encode()
        data += '<h2><a href="/preview">Explore public evidence — no sign-in</a></h2>'.encode()
        self.send_response(200)
        self.send_header(
            "Set-Cookie", f"csrf={token}; HttpOnly; SameSite=Strict; Path=/"
        )
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    def do_GET(self):
        if not self.host_ok():
            self.send_error(403)
            return
        path = urlsplit(self.path).path
        if path.startswith("/preview"):
            from .preview import render_preview

            try:
                payload = render_preview(self.path).encode()
                code = 200
            except (ValueError, KeyError, OSError, sqlite3.Error):
                payload = b"Public source unavailable"
                code = 404
            self.send_response(code)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header(
                "Content-Security-Policy",
                "default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; frame-ancestors 'none'",
            )
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(payload)
            return
        if path == "/login":
            self.login_page()
            return
        registry = self.registry()
        try:
            tenant = registry.identity(self.token())
            grants = registry.allowed(tenant) if tenant else set()
        finally:
            registry.db.close()
        if not tenant:
            self.send_response(303)
            self.send_header("Location", "/login")
            self.end_headers()
            return
        query = parse_qs(urlsplit(self.path).query)
        if path == "/investigations" or path.startswith("/investigations/"):
            from .private_runs import PrivateRuns
            from .views import STYLE, table

            private_registry = self.registry()
            try:
                if query:
                    raise ValueError("not_found")
                identifier = (
                    path.split("/")[2] if path.startswith("/investigations/") else None
                )
                rows = PrivateRuns().read(private_registry, self.token(), identifier)
                content = (
                    STYLE
                    + "<h1>Private tenant investigations</h1><p>Authenticated dataset analysis, not verified merchant ownership. No payment actions.</p>"
                )
                for row in rows:
                    content += f'<section><h2><a href="/investigations/{html.escape(row["id"], quote=True)}">Private run {html.escape(row["id"])}</a></h2>'
                    content += table(
                        ["Source", "Created", "Status"],
                        [(row["source"], row["created_at"], row["report"]["status"])],
                    )
                    if identifier:
                        content += table(
                            ["Field", "Observed"],
                            [(c["field"], c["value"]) for c in row["report"]["claims"]],
                        )
                        content += (
                            "<p>Missing: "
                            + html.escape(", ".join(row["report"]["missing_evidence"]))
                            + "</p>"
                        )
                    content += "</section>"
                if not rows:
                    content += (
                        "<p>No authorized private runs. No public-run fallback.</p>"
                    )
                data = content.encode()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                if self.command != "HEAD":
                    self.wfile.write(data)
            except (ValueError, KeyError, OSError, sqlite3.Error):
                self.send_error(404)
            finally:
                private_registry.db.close()
            return
        if set(query) - {"page", "source", "row"}:
            self.send_error(404)
            return
        requested = (
            path.split("/")[2]
            if path.startswith("/source/")
            else (query.get("source", [None])[0] if path == "/" else None)
        )
        required = (
            {requested}
            if requested
            else (
                {"policy"}
                if path == "/policy"
                else {"cfpb", "uci", "treasury", "policy"}
            )
        )
        if not required.issubset(grants):
            if path in ("/", "/quality"):
                data = (
                    "<h1>Assigned datasets</h1>"
                    + "".join(
                        f'<p><a href="/source/{s}">{s}</a></p>'
                        for s in sorted(grants)
                        if s in SOURCES
                    )
                    + "<p>Unassigned datasets denied. Full dashboard requires explicit grants to all displayed datasets and policy.</p>"
                ).encode()
                self.send_response(200)
                self.send_header("Content-Type", "text/html")
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                if self.command != "HEAD":
                    self.wfile.write(data)
            else:
                self.send_error(404)
            return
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
            + '<p>Local authenticated session. <a href="/login">Login/session controls</a></p>'
        ).encode()
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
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

    def do_POST(self):
        if self.path not in ("/login", "/logout"):
            self.denied()
            return
        if (
            not self.host_ok()
            or self.headers.get("Origin")
            != f"http://127.0.0.1:{self.server.server_port}"
        ):
            self.send_error(403)
            return
        if self.path not in ("/login", "/logout"):
            self.denied()
            return
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 1 <= size <= 4096:
                raise ValueError()
            values = parse_qs(self.rfile.read(size).decode(), strict_parsing=True)
            cookies = SimpleCookie(self.headers.get("Cookie", ""))
            csrf = cookies["csrf"].value
            if not secrets.compare_digest(csrf, values.get("csrf", [""])[0]):
                raise ValueError()
        except (ValueError, KeyError, UnicodeError):
            self.send_error(403)
            return
        registry = self.registry()
        try:
            if self.path == "/logout":
                registry.revoke(self.token())
                token = ""
            else:
                key = self.client_address[0]
                attempts = [
                    t for t in self.attempts.get(key, []) if time.time() - t < 300
                ]
                if len(attempts) >= 5:
                    self.send_error(429)
                    return
                attempts.append(time.time())
                self.attempts[key] = attempts
                token = registry.login(
                    values.get("username", [""])[0], values.get("password", [""])[0]
                )
                if not token:
                    self.send_error(401, "Login failed")
                    return
                registry.revoke(self.token())
        finally:
            registry.db.close()
        self.send_response(303)
        self.send_header(
            "Set-Cookie",
            f"session={token}; HttpOnly; SameSite=Strict; Path=/; Max-Age={3600 if token else 0}",
        )
        self.send_header("Location", "/" if token else "/login")
        self.end_headers()

    do_PUT = do_PATCH = do_DELETE = do_OPTIONS = denied

    def log_message(self, *args):
        pass


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    print(f"http://127.0.0.1:{args.port} — stop with Ctrl+C", flush=True)
    from .auth import Registry

    registry = Registry()
    registry.db.execute("DELETE FROM sessions")
    registry.db.commit()
    registry.db.close()
    ThreadingHTTPServer(("127.0.0.1", args.port), Handler).serve_forever()


if __name__ == "__main__":
    main()
