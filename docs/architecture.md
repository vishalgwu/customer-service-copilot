# Architecture and typed contracts

Implementation update: [CFPB ingestion](ingestion.md) provides a separate public research-data connector, Python CLI and local SQLite store. It does not authenticate customers or replace trusted payment evidence. The operational architecture below remains planned; VM integration is deferred.

## Evidence pipeline

### Source map and extensible pilot

The first pilot uses one connector per source and one company's reviewed policy. The blueprint is extensible as needs emerge; it is not a promise that the design is final forever. “PJ vectors” is ambiguous: PostgreSQL pgvector is a proposed interpretation and optional retrieval technology, pending clarification.

| Source | Processing and restricted storage | Retrieval / authority |
|---|---|---|
| SQL Server transactions | Read-only parameterized vetted queries; deterministic aggregates; normalized evidence snapshot | Authoritative transaction amounts/relationships within the source's remit; tenant filters before reads |
| Payment API | Trusted structured payment/ownership/status records; restricted snapshots and provider references | Authoritative provider lifecycle; fresh checks for gate/execution |
| VM service/event logs | Bounded identifier/time-window reads, deduplication, sanitized evidence | Diagnostic event provenance; never independent money authority |
| Policy PDFs | Preserve original/version/hash and page provenance in restricted storage; extraction/OCR if scanned; review extracted rules | Approved structured versioned rules govern decisions; original page citations explain provenance |
| Runbooks/support notes | Redact, chunk, retain source spans/version; treat text as untrusted | Supporting context, never executable policy |
| Optional PostgreSQL pgvector | Redacted policy/runbook chunks and embeddings with tenant/version/effective-date metadata | Semantic candidate retrieval plus citations; authoritative applicability still checked deterministically |

```mermaid
flowchart LR
    SQL[SQL Server] --> AGG[Vetted queries / aggregates]
    API[Payment API] --> FACT[Trusted payment facts]
    VM[VM logs] --> LOG[Bounded filtered events]
    PDF[Versioned policy PDFs] --> OCR[Extract / OCR with page provenance]
    OCR --> REVIEW[Policy owner review / executable rules]
    OCR --> CHUNK[Redacted cited chunks]
    NOTES[Runbooks / notes] --> CHUNK
    CHUNK --> VECTOR[Optional pgvector / filtered semantic retrieval]
    AGG --> EVID[Normalized authorized evidence]
    FACT --> EVID
    LOG --> EVID
    VECTOR --> EVID
    REVIEW --> ENGINE[Deterministic policy engine]
    EVID --> ENGINE
```

SQL/code owns exact amounts; vectors never determine money or policy applicability. Semantic filters narrow candidates but do not replace access checks or company-approved effective-date rules. New connectors must satisfy the same evidence, freshness, isolation and evaluation contracts.

Assign each customer one stable opaque UUID once and reuse it across cases. Enforce global uniqueness with a database UUID primary key, while tenant ownership and server-side access rules control every lookup; uniqueness does not confer access. Encode no PII in the UUID. Keep customer identity distinct from case, payment, refund-intent and attempt IDs. Maintain protected identity mappings separately, with transactional creation/lookup to avoid duplicate customer records during concurrent onboarding.

Authorize tenant and role before any lookup, including cache reads. Resolve a customer UUID through a separately protected identity mapping service; UUIDs are pseudonymous identifiers, not anonymity or authorization. Parameterized SQL computes settled/refunded totals in integer minor units grouped by currency and provider transaction IDs. Never infer duplication from equal amounts alone. Filter logs by authorized identifiers and bounded time windows; collapse repeated events while retaining counts and original references. Retrieve versioned policy passages and source spans from notes. Notes cannot override provider facts or approved policies.

Normalize time zones to UTC while preserving original event time, ingestion time, source version and status vocabulary. Deduplicate by source event ID and stable transaction identity, not by textual similarity. Preserve conflicting records rather than silently selecting the newest. Apply source-specific freshness limits: proposed 60 seconds for action-critical payment status and 24 hours for reviewed policies, subject to business validation. Re-fetch payment status immediately before execution.

Illustrative evidence envelope (contract proposal):

```json
{
  "schema_version": "1",
  "case_id": "synthetic-case-001",
  "tenant_id": "synthetic-tenant",
  "customer_uuid": "00000000-0000-4000-8000-000000000001",
  "source": "payment_api",
  "record_id": "synthetic-charge-2",
  "observed_at": "2026-12-16T12:00:00Z",
  "event_at": "2026-12-16T11:59:00Z",
  "status": "settled",
  "amount_minor": 2500,
  "currency": "USD",
  "source_version": "fixture-v1",
  "content_hash": "computed-at-ingestion",
  "provenance_ref": "restricted-evidence-reference",
  "freshness": "fresh"
}
```

MCP can expose typed capabilities such as `read_payment(authorized_scope, transaction_id)`, `aggregate_transactions(authorized_scope, window)`, `read_events(authorized_scope, correlation_id, window)` and `search_policy(authorized_scope, query, version)`. Runtime schema validation rejects unknown fields, excessive windows and oversized responses. The server derives scope from authenticated claims rather than trusting model-supplied tenant IDs. MCP contracts improve interoperability; they are not a security boundary. Credentials and authorization live in trusted services.

The agent returns a constrained diagnosis enum, evidence IDs, unresolved questions and optional proposed action. Validate every cited ID against retrieved, authorized records. Schema validity does not establish factual correctness. A separate validator checks amounts, currency, settlement relationships, freshness and policy version. Unsupported claims trigger revision within budget or escalation.

## Routing and bounded investigation

The deterministic pre-agent gate runs on trusted structured payment, ownership and amount records after authorized retrieval and before any investigation-agent invocation. A proposed configurable USD 50 threshold admits only amounts <=5,000 USD minor units with clear ownership, consistent payment status and no fraud flags. Above-threshold, unknown, conflicting or risky cases go directly to the human queue with zero agent invocations. Non-USD/FX cases escalate until an explicit currency policy exists. Check both validated requested and candidate amounts plus cumulative exposure across related cases/intents; splitting requests must not evade the threshold. Untrusted complaint text cannot establish an amount or ownership. The initial complaint/account mismatch requires deterministic reconciliation of trusted records; unresolved conflict takes the human path. A later amount/risk change immediately stops investigation and escalates. MVP agent eligibility never authorizes a refund: every refund requires a human approval.

Use a small model for intent classification and a stronger model for ambiguous synthesis. Compare routing against a single stronger-model baseline using identical held-out cases, safety constraints, latency and cost. Low-confidence classification escalates to stronger synthesis only within the approved privacy and capability envelope. Model/provider failure produces a deterministic partial-evidence response or human escalation; it never enables an unreviewed model or weaker action controls.

Initial proposed caps: four investigation steps, eight total read calls, 60 seconds complex investigation wall time followed by stop/escalation, 12,000 input tokens, 2,000 output tokens and USD 0.10 model cost per ordinary case (infrastructure separate). Ordinary brief target is <=15 seconds. These are unmeasured targets requiring validation. Tool selection is allowlisted per workflow stage; the investigation agent has no payment write tool. Independent readers are ordinary parallel tasks, not separate agents.

The consolidated [policy/provider specification](policy-provider.md) defines company-approved policy applicability, simulator publication, restricted identities, second provider approval where available, explicit execution states and durable inbox/polling reconciliation. It governs lifecycle terminology; the original generic state descriptions are conceptual aliases.

## State and cache distinctions

Session state holds operator interaction and expires with the session. Durable workflow state stores stage, evidence references, versioned decisions, approvals, action ledger and reconciliation progress across worker crashes. Bounded model context contains only the selected minimized evidence and current question. A model KV cache accelerates token processing and is neither business memory nor an audit ledger. Application caches hold scoped source results with tenant-aware keys, TTLs and invalidation; payment write decisions require fresh reads regardless of cache hits. No cache may cross tenant or role boundaries.

## Architecture decisions

1. Fixed DAG plus one bounded agent: reproducible controls with flexibility only where next-step choice depends on evidence. Revisit only if measured case complexity justifies more orchestration.
2. SQL/code before model: exact totals and compact evidence improve correctness and reduce context cost; retain provenance so compression remains inspectable.
3. Durable workflow and action ledger: operational overhead is justified by refunds surviving crashes and ambiguous network outcomes.
4. Human approval first: slower handling buys a reviewed action boundary while evidence quality and policy coverage are established.
5. Mock payment provider first: failure injection is repeatable and cannot move real funds. Production credentials remain outside the repository.
