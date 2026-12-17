"""Run from repository root: python -m copilot fetch --limit 5."""

import argparse
import json
from pathlib import Path

from .ingest import Client, Store, Unavailable, simulated_failure


def main():
    parser = argparse.ArgumentParser(
        description="CFPB metadata only; no refund or identity inference"
    )
    parser.add_argument("command", choices=("fetch", "status", "list", "show"))
    parser.add_argument(
        "--source-id", help="CFPB complaint ID for show; not a customer UUID"
    )
    parser.add_argument(
        "--simulate-failure",
        action="store_true",
        help="Offline transport failure; uses only an exact-query cache",
    )
    parser.add_argument("--db", default="runtime/cfpb.sqlite3")
    parser.add_argument("--limit", type=int, default=10)
    parser.add_argument("--page-size", type=int, default=10)
    for name in ("company", "product", "date-received-min", "date-received-max"):
        parser.add_argument("--" + name)
    args = parser.parse_args()
    Path(args.db).parent.mkdir(parents=True, exist_ok=True)
    store = Store(args.db)
    try:
        if args.command == "status":
            result = store.status()
        elif args.command in ("list", "show"):
            if args.command == "show" and not args.source_id:
                parser.error("show requires --source-id")
            result = {
                "mode": "local_read",
                "records": store.records(args.limit, args.source_id),
            }
        else:
            filters = {
                k: getattr(args, k)
                for k in (
                    "company",
                    "product",
                    "date_received_min",
                    "date_received_max",
                )
                if getattr(args, k) is not None
            }
            client = (
                Client(transport=simulated_failure)
                if args.simulate_failure
                else Client()
            )
            result = store.ingest(
                client, limit=args.limit, page_size=args.page_size, **filters
            )
            result["simulated_failure"] = args.simulate_failure
            result["record_count"] = len(result.pop("records"))
        print(json.dumps(result, indent=2))
        return 2 if result.get("mode") == "unavailable" else 0
    except ValueError:
        parser.error("invalid bounded query or filter")
    except Unavailable as error:
        print(json.dumps({"mode": "unavailable", "reason": str(error)}))
        return 2
    finally:
        store.close()


if __name__ == "__main__":
    raise SystemExit(main())
