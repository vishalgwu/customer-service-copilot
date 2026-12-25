"""Export only dedicated public preview HTML, never copy runtime files."""

import hashlib
import json
from pathlib import Path

from .ingest import now
from .preview import render_preview


def export(destination=Path("work/public-site")):
    destination.mkdir(parents=True, exist_ok=True)
    if any(destination.iterdir()):
        raise ValueError("use_empty_destination")
    manifest = {
        "exported_at": now(),
        "kind": "public_static_snapshot_not_live",
        "files": {},
    }
    for route, filename in (
        ("/preview", "index.html"),
        ("/preview/cfpb", "cfpb.html"),
        ("/preview/uci", "uci.html"),
        ("/preview/treasury", "treasury.html"),
        ("/preview/policy", "policy.html"),
        ("/preview/investigations", "investigations.html"),
    ):
        content = render_preview(route)
        content = content.replace('<a href="/login">Private workspace login</a>', "")
        for source in ("cfpb", "uci", "treasury", "policy", "investigations"):
            content = content.replace("/preview/" + source, source + ".html")
        content = content.replace('href="/preview"', 'href="index.html"')
        content += """<footer><p>Static public evidence snapshot, not a live financial system. No login or private backend is deployed.</p><p>Sources: CFPB public complaint API; Chen,D. Online Retail II, UCI DOI10.24432/C5CG6D (CC BY4.0); U.S. Treasury Daily Treasury Statement (rounded USD millions). Policy: publisher reference only.</p><a href="https://github.com/vishalgwu/customer-service-copilot">Project source and limitations</a></footer>"""
        content = (
            '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Customer Care public evidence</title>'
            + content
            + "</html>"
        )
        for forbidden in (
            "reviewer_attribution",
            "STRIPE_READ_ONLY_API_KEY",
            "human-review.json",
            "auth.sqlite3",
            "session=",
        ):
            if forbidden in content:
                raise ValueError("private_field_rejected")
        body = content.encode()
        (destination / filename).write_bytes(body)
        manifest["files"][filename] = hashlib.sha256(body).hexdigest()
    (destination / "manifest.json").write_text(json.dumps(manifest, indent=2))
    (destination / ".nojekyll").touch()
    return manifest


if __name__ == "__main__":
    print(json.dumps(export(), indent=2))
