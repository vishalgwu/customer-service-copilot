# Safety, action protocol and failure handling

## Refund protocol

The policy engine computes remaining refundable settled amount in integer minor units, checks tenant, role, policy limits, currency, settlement identity, existing refunds and evidence validity. It returns eligible, ineligible or insufficient evidence with reason codes. The model only explains that decision.

Persist a refund intent before calling the provider. A stable idempotency key derives from tenant, settled charge and a persisted logical refund intent ID; retrying the same intent reuses its key. A unique business constraint and transactional lock/compare-and-swap prevent concurrent cases refunding the same eligible amount. Legitimate later partial refunds require distinct reviewed intents and an updated remaining-balance check.

Approval binds approver identity, exact charge, amount, currency, destination, policy version, evidence digest and expiry. Any material change invalidates approval. The gateway rechecks authority, balance, freshness, policy, approval and intent state immediately before execution. Only the gateway holds write credentials. Approval is not blanket permission for future model-generated actions.

Persist provider operation IDs and transition through proposed, approved, executing, outcome_unknown, succeeded, rejected or escalated. On timeout after a potential success, mark outcome_unknown; query provider status by idempotency key/operation ID and reconcile webhook events before any retry. If the provider cannot establish the outcome, hold and escalate. UUIDs and retries alone do not guarantee exactly-once execution. Provider idempotency windows, webhook delays and external/manual refunds remain explicit residual risks.

## Failure matrix

| Failure | Detection | Required behavior |
|---|---|---|
| Payment API unavailable | Deadline / circuit breaker | Partial diagnosis; block refund |
| SQL or logs missing | Source coverage flags | Show missing evidence; escalate if material |
| Stale or conflicting facts | Freshness / relationship checks | Re-fetch; unresolved conflict blocks action |
| Two equal legitimate purchases | Distinct order and settlement IDs | No duplicate inference from amount |
| Authorization versus settlement | Normalized provider lifecycle | Explain hold; no unsupported refund |
| Already refunded / concurrent worker | Fresh balance / unique intent / lock | Return existing result or reject excess |
| Timeout after provider success | Unknown outcome state | Reconcile; never issue a fresh refund blindly |
| Malicious note or API text | Untrusted-data boundary / scanning | Ignore instructions; restrict tools; record attempt |
| Cross-tenant query | Server-side claims / row policies | Deny before retrieval and cache lookup |
| Model unavailable or over budget | Deadline / token and cost counters | Deterministic escalation with available evidence |
| Worker crash | Durable checkpoint and lease | Resume safely; reconcile executing intent |
| Approval expired or evidence changed | Digest and expiry validation | Require a new exact-action approval |

Use bounded exponential backoff with jitter only for classified safe reads or provider-documented idempotent operations: proposed three attempts with 250 ms initial delay, 2 s maximum and a total deadline. Honor rate limits and Retry-After within the deadline. Enforce per-tenant quotas, bounded queues, timeouts and circuit breakers; half-open probes must be safe reads. Durable checkpoints allow partial results and resumable work without resetting action identity.

## Injection, privacy and retention

Validate input shape, query length, identifier formats and allowed filters. Treat all retrieved text as untrusted data separated from system instructions. Use least privilege, allowlists, read-only readers, parameterized SQL and trusted action policy enforcement. Input/output/log privacy and injection scanning adds defense but filtering alone cannot eliminate prompt injection. Test indirect instructions in notes, policies and tool responses.

Minimize PII before model requests and traces; use case-scoped references instead of names, email, addresses or payment credentials. Raw payloads remain encrypted in restricted storage with separate access audit and keys. Redaction failures block model submission. Never store card security codes or payment secrets. Scan generated responses and audit events as well as inputs.

Proposed retention defaults pending business/legal review: raw diagnostic payloads 7 days, minimized evidence 30 days, redacted operational traces 30 days, action/approval audit 365 days. Identity mappings have separate permissions and deletion schedules. Deletion propagates to indices, caches, model-facing stored artifacts and backup expiry; keep a minimal lawful audit record only when required. Document legal holds, access/export requests and deletion verification. Public fixtures must be synthetic and reviewed.

## Risks and owners

Payment owner validates provider idempotency and settlement semantics. Security owner validates tenant isolation and identity-map controls. Support policy owner reviews eligibility and escalation thresholds. Operations owner owns unknown-outcome queues and reconciliation SLOs. Product owner resolves the tradeoff between missed eligible refunds and incorrect payouts using explicit error costs. Unresolved provider outcomes and unsupported policy exceptions always remain human work.
