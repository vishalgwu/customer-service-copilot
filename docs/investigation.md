# Deterministic read-only public investigation foundation

## Explicit versioned invalidation and reattempt

```powershell
python -m copilot.investigation invalidate --run-id YOUR_RUN_ID --checkpoint recorded_public_evidence
python -m copilot.investigation reattempt --run-id YOUR_RUN_ID --checkpoint recorded_public_evidence --request-id YOUR_UNIQUE_REQUEST_ID
python -m copilot.investigation reattempt --run-id YOUR_RUN_ID --checkpoint source_grain --request-id YOUR_SECOND_REQUEST_ID
python -m copilot.investigation reattempt --run-id YOUR_RUN_ID --checkpoint public_brief --request-id YOUR_THIRD_REQUEST_ID
python -m copilot.investigation history --run-id YOUR_RUN_ID
python -m copilot.investigation resume --run-id YOUR_RUN_ID
```

Revisions are append-only application records in a serialized SQLite transaction, content-hashed with parent lineage and collector/schema/engine/input versions. Database owner can rewrite them; not immutable. Explicit source-evidence invalidation propagates to grain and brief only, preserving unrelated outcomes. Resume reports invalidated steps requiring explicit reattempt rather than silently reusing them. Three reattempts per checkpoint across the run's revision lineage, one-second cooldown, no sleeping/network loop; request IDs deduplicate repeated requests. Policy review and request inputs cannot be retried as network steps. Capability rechecks remain unavailable; provider_request_made=false. This layer reads local genuine snapshots only; existing external readers retain their own bounded retry rules.

Changed current snapshot rejects reattempt and requires a new content-addressed run; old replay remains historical. There is no automatic source refresh. Crash within transaction rolls back; no external side effect or persisted running state exists to reconcile. Collector-version mismatch/corrupt hashes fail closed. Revision history is separate from unchanged semantic report replay, not a claim that a newer revision has new financial evidence. Manual invalidation is explicitly operator-requested, never described as a real outage or external source change.

## Durable resume

`run` now atomically records seven evidence-gathering checkpoints. `python -m copilot.investigation resume --run-id YOUR_RUN_ID` reuses hash-verified outcomes; `status` shows states and attempt timestamps. Recorded public evidence, grain validation and brief succeed; ownership connector and merchant evidence are unavailable, request amount unknown, applicable policy blocked. These are capability/input assessments, NOT invented provider failures. No merchant request is made. Current implementation does not retry unavailable credentials or wait for approval; there is no transient network gatherer here, so no retry loop. Existing read connectors retain their separate bounded retries.

SQLite BEGIN IMMEDIATE serializes resumes. A crash during the transaction rolls back incomplete checkpoint work while preserving previous committed evidence. There is no claim of per-network-operation running recovery because no network dispatch occurs in this layer. Resume never changes attempts or timestamps on reused steps. Changed snapshots create different content-addressed runs; old snapshots are historical, never refreshed financial evidence. Engine semantics are version-bound; policy is a fixed unadopted reference, not an executable reviewed version. A later authorized policy/gatherer integration must introduce a new engine/versioned input contract.

Seven checkpoints with three succeeded does not mean financial completion. Missing request, unavailable authorized source, blocked review and unsupported aggregate grain are distinct. CLI creation writes only public run/checkpoint artifacts; preview reads sanitized outcomes. Private tenant cases remain unimplemented. Hash integrity is not immutable storage or authenticated audit.

Live brief now displays verified recorded-input replay equality, engine version, input/report hashes and run IDs. This check occurs when the static page is exported, not on a public live backend. Source-field citations refer to recorded snapshots; fetched_at is local provenance. Replay is deterministic output comparison, not source freshness, merchant verification or eligibility. Existing genuine CFPB35643349 and UCI sheet1-row2 reruns retained identical run IDs and reports.

```powershell
python -m copilot.investigation list --source cfpb
python -m copilot.investigation run --source cfpb --record 35643349
python -m copilot.investigation run --source uci --record sheet1-row2
# Copy actual run_id from output:
python -m copilot.investigation show --run-id YOUR_RUN_ID
python -m copilot.investigation replay --run-id YOUR_RUN_ID
```

Genuine record references generate real analysis runs, not invented customer cases. Five deterministic steps load a single registered namespace, classify grain, cite observed fields with input hashes, identify trusted-evidence gaps and compose a brief. No LLM or paid services. UCI amounts never become captured/refund amounts; CFPB metadata does not prove a complaint; Treasury aggregates reject individual billing investigation. Missing requested refund amount leaves the USD50 gate unknown, not passed.

Runs are public-source-only, globally shareable analyses, never tenant-owned private investigations. No private connector is accepted. Hash-bound source snapshots/engine version make repeated runs idempotent and recorded-input replay deterministic; source changes create new run IDs. Replay does not assert current source freshness or execute writes. Local JSON uses atomic replacement, not immutable audit guarantees. Policy is explicitly an unadopted reference; no private review state or protected full source is included. Publisher PDF availability is labeled historical/404.

Guest route `/preview/investigations` reads existing verified runs only. Static `investigations.html` publishes sanitized public facts/trajectory/gaps, no auth/review/merchant data. CLI alone creates runs; web GET never writes. Run completion is not refund approval, queue submission or customer ownership. Applicable approved policy, authorized merchant evidence and authenticated private case workflow remain later work. Credentials/business authority are not required to develop this public analysis foundation, but cannot be invented to clear its gaps.
