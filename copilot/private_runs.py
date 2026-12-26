"""Tenant-owned local analysis storage, separate from public run/export paths."""

import argparse
import getpass
import json
import sqlite3
import uuid
from pathlib import Path

from .auth import Registry
from .ingest import now
from .investigation import analyze, digest, inputs

PATH = Path(__file__).resolve().parent.parent / "runtime/private-investigations.sqlite3"


class PrivateRuns:
    def __init__(self, path=PATH):
        self.path = Path(path)

    def create(self, registry, token, source, record):
        tenant = registry.identity(token)
        if not tenant or source not in registry.allowed(tenant):
            raise ValueError("not_found")
        report = analyze(source, record, inputs(source, record))
        identifier = str(uuid.uuid4())
        self.path.parent.mkdir(parents=True, exist_ok=True)
        db = sqlite3.connect(self.path, timeout=10)
        try:
            db.execute(
                "CREATE TABLE IF NOT EXISTS runs(tenant TEXT,id TEXT,source TEXT,revision INTEGER,body TEXT,hash TEXT,created TEXT,PRIMARY KEY(tenant,id))"
            )
            with db:
                db.execute(
                    "INSERT INTO runs VALUES(?,?,?,?,?,?,?)",
                    (
                        tenant,
                        identifier,
                        source,
                        1,
                        json.dumps(report),
                        digest(report),
                        now(),
                    ),
                )
        finally:
            db.close()
        return identifier

    def read(self, registry, token, identifier=None):
        tenant = registry.identity(token)
        if not tenant:
            raise ValueError("not_found")
        grants = registry.allowed(tenant)
        if not self.path.exists():
            if identifier:
                raise ValueError("not_found")
            return []
        db = sqlite3.connect(self.path.resolve().as_uri() + "?mode=ro", uri=True)
        try:
            rows = db.execute(
                "SELECT id,source,revision,body,hash,created FROM runs WHERE tenant=? AND (? IS NULL OR id=?) ORDER BY created DESC LIMIT 25",
                (tenant, identifier, identifier),
            ).fetchall()
            result = []
            for key, source, revision, body, hashed, created in rows:
                if source not in grants:
                    continue
                report = json.loads(body)
                if digest(report) != hashed:
                    raise ValueError("integrity_failure")
                result.append(
                    dict(
                        id=key,
                        source=source,
                        revision=revision,
                        created_at=created,
                        report=report,
                    )
                )
            if identifier and not result:
                raise ValueError("not_found")
            return result
        finally:
            db.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("create", "list", "show", "replay"))
    parser.add_argument("--username", required=True)
    parser.add_argument("--source", choices=("cfpb", "uci", "treasury"))
    parser.add_argument("--record")
    parser.add_argument("--run-id")
    args = parser.parse_args()
    registry = Registry()
    token = None
    try:
        token = registry.login(
            args.username, getpass.getpass("Local account password: ")
        )
        if not token:
            raise ValueError("not_found")
        repository = PrivateRuns()
        if args.command == "create":
            result = {
                "private_run_id": repository.create(
                    registry, token, args.source, args.record
                )
            }
        else:
            result = repository.read(registry, token, args.run_id)
            if args.command == "replay":
                for row in result:
                    report = row["report"]
                    basis = report["inputs"]
                    if (
                        analyze(
                            report["source"],
                            report["record_reference"],
                            basis["snapshot"],
                        )
                        != report
                    ):
                        raise ValueError("replay_mismatch")
                result = {"exact_recorded_input_replay": True, "runs": len(result)}
        print(json.dumps(result, indent=2))
    except (ValueError, KeyError, TypeError, OSError, sqlite3.Error):
        print(json.dumps({"status": "unavailable_or_unauthorized"}))
        return 2
    finally:
        if token:
            registry.revoke(token)
        registry.db.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
