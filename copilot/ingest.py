"""Bounded public read connector and transactional minimized snapshot storage."""

import hashlib
import json
import math
import random
import sqlite3
import time
from datetime import date, datetime, timezone
from email.utils import parsedate_to_datetime
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ENDPOINT = (
    "https://www.consumerfinance.gov/data-research/consumer-complaints/search/api/v1/"
)
FIELDS = (
    "product",
    "sub_product",
    "issue",
    "sub_issue",
    "company",
    "company_response",
    "company_public_response",
    "timely",
)
DATES = ("date_received", "date_sent_to_company")


class Unavailable(Exception):
    """Sanitized connector failure; never contains response bodies."""


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def text(value: object) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str) or len(value) > 1024:
        raise ValueError("invalid_field")
    return value


def timestamp(value: object, required: bool = False) -> str | None:
    value = text(value)
    if value is None and not required:
        return None
    if not value:
        raise ValueError("invalid_timestamp")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            raise ValueError()
    except ValueError:
        raise ValueError("invalid_timestamp") from None
    return value


def normalize(raw: object, fetched_at: str, as_of: str | None) -> dict:
    if not isinstance(raw, dict):
        raise ValueError("invalid_record")
    identifier = raw.get("complaint_id")
    if isinstance(identifier, bool) or not isinstance(identifier, (int, str)):
        raise ValueError("invalid_id")
    identifier = str(identifier)
    if not identifier.isascii() or not identifier.isdigit() or len(identifier) > 20:
        raise ValueError("invalid_id")
    record = {key: text(raw.get(key)) for key in FIELDS}
    for key in DATES:
        value = text(raw.get(key))
        if value:
            try:
                if len(value) == 10:
                    date.fromisoformat(value)
                else:
                    timestamp(value, required=True)
            except ValueError:
                raise ValueError("invalid_date") from None
        record[key] = value
    record.update(
        source="cfpb",
        source_record_id=identifier,
        schema_version=1,
        fetched_at=fetched_at,
        as_of=as_of,
        source_url=ENDPOINT,
    )
    return record


def request_json(url, timeout):
    request = Request(url)
    with urlopen(request, timeout=timeout) as response:
        body = response.read(2_000_001)
    if len(body) > 2_000_000:
        raise Unavailable("response_too_large")
    return json.loads(body)


def retry_after(value):
    try:
        seconds = float(value)
    except (ValueError, TypeError):
        try:
            seconds = (
                parsedate_to_datetime(value) - datetime.now(timezone.utc)
            ).total_seconds()
        except (ValueError, TypeError, OverflowError):
            return 0
    return max(0, seconds) if math.isfinite(seconds) else 6


class Client:
    def __init__(self, transport=request_json, sleep=time.sleep, jitter=random.random):
        self.transport, self.sleep, self.jitter = transport, sleep, jitter

    def page(self, params):
        url = ENDPOINT + "?" + urlencode(params)
        for attempt in range(3):
            delay = 0
            try:
                return self.transport(url, 10)
            except HTTPError as error:
                if error.code not in (429, 500, 502, 503, 504):
                    raise Unavailable("http_rejected") from None
                delay = retry_after(error.headers.get("Retry-After"))
            except (URLError, TimeoutError, ConnectionError):
                pass
            except (ValueError, UnicodeError):
                raise Unavailable("invalid_response") from None
            if attempt == 2 or delay > 5:
                raise Unavailable("read_unavailable")
            self.sleep(max(delay, min(2, 0.25 * 2**attempt + 0.1 * self.jitter())))

    def fetch(self, limit=10, page_size=10, **filters):
        if type(limit) is not int or not 1 <= limit <= 100:
            raise ValueError("limit must be 1..100")
        if type(page_size) is not int or not 1 <= page_size <= 100:
            raise ValueError("page_size must be 1..100")
        allowed = {"company", "product", "date_received_min", "date_received_max"}
        if set(filters) - allowed:
            raise ValueError("unsupported_filter")
        filters = {k: text(v) for k, v in filters.items() if v is not None}
        for key in ("date_received_min", "date_received_max"):
            if key in filters:
                date.fromisoformat(filters[key])
        if filters.get("date_received_min", "") > filters.get(
            "date_received_max", "9999"
        ):
            raise ValueError("invalid_date_range")
        records, errors, offset, as_of, stale = [], [], 0, None, False
        fetched = now()
        while offset < limit:
            size = min(page_size, limit - offset)
            data = self.page(
                dict(
                    filters,
                    frm=offset,
                    size=size,
                    no_aggs="true",
                    no_highlight="true",
                    sort="created_date_desc",
                )
            )
            try:
                hits = data["hits"]["hits"]
                meta = data.get("_meta", {})
                if (
                    not isinstance(hits, list)
                    or len(hits) > size
                    or not isinstance(meta, dict)
                ):
                    raise ValueError()
                as_of = timestamp(meta.get("last_updated"))
                if any(
                    type(meta[k]) is not bool
                    for k in ("is_data_stale", "has_data_issue")
                    if k in meta
                ):
                    raise ValueError()
                if data.get("timed_out") or data.get("_shards", {}).get("failed", 0):
                    raise ValueError()
                stale = stale or bool(
                    meta.get("is_data_stale") or meta.get("has_data_issue")
                )
            except (KeyError, TypeError, ValueError, AttributeError):
                raise Unavailable("invalid_envelope") from None
            for hit in hits:
                try:
                    records.append(
                        normalize(
                            hit.get("_source") if isinstance(hit, dict) else None,
                            fetched,
                            as_of,
                        )
                    )
                except ValueError as error:
                    errors.append(str(error))  # fixed codes only; never raw content
            offset += len(hits)
            if len(hits) < size:
                break
            if offset < limit:
                self.sleep(0.2)
        if errors:
            raise Unavailable("quarantined_records_" + str(len(errors)))
        return dict(
            records=records,
            fetched_at=fetched,
            as_of=as_of,
            stale=stale,
            source="cfpb",
            schema_version=1,
        )


class Store:
    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS complaints (source_id TEXT PRIMARY KEY, payload TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS snapshots (query_key TEXT PRIMARY KEY, payload TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS runs (id INTEGER PRIMARY KEY, at TEXT, mode TEXT, reason TEXT);
        """)

    def close(self):
        self.db.close()

    def ingest(self, client, **query):
        key = hashlib.sha256(json.dumps(query, sort_keys=True).encode()).hexdigest()
        try:
            snapshot = client.fetch(**query)
        except Unavailable as error:
            reason = str(error)
            row = self.db.execute(
                "SELECT payload FROM snapshots WHERE query_key=?", (key,)
            ).fetchone()
            try:
                snapshot = json.loads(row[0]) if row else None
                if snapshot is not None:
                    if (
                        not isinstance(snapshot, dict)
                        or snapshot.get("source") != "cfpb"
                    ):
                        raise ValueError()
                    timestamp(snapshot["fetched_at"], required=True)
                    timestamp(snapshot["as_of"])
                    if snapshot["schema_version"] != 1 or not isinstance(
                        snapshot["records"], list
                    ):
                        raise ValueError()
                    if len(snapshot["records"]) > 100:
                        raise ValueError()
                    snapshot["records"] = [
                        normalize(
                            dict(r, complaint_id=r["source_record_id"]),
                            snapshot["fetched_at"],
                            snapshot["as_of"],
                        )
                        for r in snapshot["records"]
                    ]
            except (ValueError, KeyError, TypeError):
                snapshot, reason = None, "corrupt_cache"
            mode = "stale_cache" if snapshot is not None else "unavailable"
            with self.db:
                self.db.execute(
                    "INSERT INTO runs(at,mode,reason) VALUES(?,?,?)",
                    (now(), mode, reason),
                )
            if snapshot is None:
                return dict(
                    mode=mode,
                    stale=True,
                    source="cfpb",
                    reason=reason,
                    records=[],
                    fetched_at=None,
                    as_of=None,
                )
            return dict(snapshot, mode=mode, stale=True, reason=reason)
        with self.db:
            for record in snapshot["records"]:
                self.db.execute(
                    "INSERT INTO complaints VALUES(?,?) ON CONFLICT(source_id) DO UPDATE SET payload=excluded.payload",
                    (record["source_record_id"], json.dumps(record)),
                )
            self.db.execute(
                "INSERT INTO snapshots VALUES(?,?) ON CONFLICT(query_key) DO UPDATE SET payload=excluded.payload",
                (key, json.dumps(snapshot)),
            )
            self.db.execute(
                "INSERT INTO runs(at,mode,reason) VALUES(?,?,?)", (now(), "live", None)
            )
        return dict(snapshot, mode="live", reason=None)

    def status(self):
        last = self.db.execute(
            "SELECT at,mode,reason FROM runs ORDER BY id DESC LIMIT 1"
        ).fetchone()
        return dict(
            stored_records=self.db.execute(
                "SELECT count(*) FROM complaints"
            ).fetchone()[0],
            last_run=dict(zip(("at", "mode", "reason"), last)) if last else None,
        )

    def records(self, limit: int = 5, source_id: str | None = None) -> list[dict]:
        """Read bounded normalized allowlisted metadata, never raw payloads."""
        if type(limit) is not int or not 1 <= limit <= 100:
            raise ValueError("invalid_limit")
        if source_id is not None and (
            not source_id.isascii() or not source_id.isdigit() or len(source_id) > 20
        ):
            raise ValueError("invalid_id")
        rows = self.db.execute(
            "SELECT payload FROM complaints WHERE (? IS NULL OR source_id=?) ORDER BY source_id LIMIT ?",
            (source_id, source_id, limit),
        ).fetchall()
        result = []
        for row in rows:
            try:
                record = json.loads(row[0])
                result.append(
                    normalize(
                        dict(record, complaint_id=record["source_record_id"]),
                        record["fetched_at"],
                        record["as_of"],
                    )
                )
            except (ValueError, KeyError, TypeError):
                raise Unavailable("corrupt_stored_record") from None
        return result


def simulated_failure(url: str, timeout: int) -> dict:
    """Deterministic offline failure, no network request or system changes."""
    raise Unavailable("simulated_transport_failure")
