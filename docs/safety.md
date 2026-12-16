# Safety, action protocol and failure handling

## Refund protocol

Before investigation, a deterministic gate checks trusted structured requested/candidate amounts, ownership, payment status and risk flags. Proposed company-configurable USD 50 threshold: >5,000 minor units, unknown amount, disputed/unclear ownership, suspected fraud or conflicting payment status go directly to humans with no investigation agent invocation. Non-USD/FX ambiguity escalates pending explicit policy. Check cumulative related exposure to prevent splitting; later risk/threshold changes stop the agent and escalate. All MVP refunds, including those <=USD 50, require human approval. These controls are specifications, not implemented or validated behavior.

The policy engine computes remaining refundable settled amount in integer minor units, checks tenant, role, policy limits, currency, settlement identity, existing refunds and evidence validity. It returns eligible, ineligible or insufficient evidence with reason codes. The model only explains that decision.

Persist a refund intent before calling the provider. A stable idempotency key derives from tenant, settled charge and a persisted logical refund intent ID; retrying the same intent reuses its key. A unique business constraint and transactional lock/compare-and-swap prevent concurrent cases refunding the same eligible amount. Legitimate later partial refunds require distinct reviewed intents and an updated remaining-balance check.

Distinguish tenant-scoped customer UUID (protected identity mapping), case UUID (investigation), original payment ID (provider settlement), durable refund-intent UUID (one logical action), and attempt/trace IDs (individual calls and diagnostics). Never use customer UUID plus amount as the action identity: equal amounts on different legitimate payments must remain distinct. Bind each intent to canonical validated tenant/payment, integer amount in minor units and currency; reject changed arguments under the same intent. Changed amounts or new keys must not bypass business-level duplicate checks. Persist intent and reservation before dispatch. Atomic reservations, unique business constraints and serialized balance updates enforce `refunded + reserved <= settled` per payment/currency; unknown outcomes retain reservations until reconciled. New partial-refund intents require fresh eligibility, cumulative exposure checks and exact approval.

Approval binds approver identity, exact charge, amount, currency, destination, policy version, evidence digest and expiry. Any material change invalidates approval. The gateway rechecks authority, balance, freshness, policy, approval and intent state immediately before execution. Only the gateway holds write credentials. Approval is not blanket permission for future model-generated actions.

Persist provider operation IDs and use the [canonical lifecycle and reconciliation protocol](policy-provider.md): awaiting_approval, approved, submitting, submitted, pending, succeeded, failed, uncertain and authorized canceled/expired states. On timeout after potential success, mark uncertain and reconcile before retry. Submitted is not bank credited. Keep the app ledger beyond provider key expiry. UUIDs and retries alone do not guarantee exactly-once execution; provider semantics and external/manual refunds remain residual risks.

Company-approved eligibility rules are distinct from the pre-agent threshold. Missing/ambiguous policy escalates. Revalidate applicable policy changes while approval is pending. Provider-side review, where supported and verified, supplements application approval; denial/expiry blocks execution. See the consolidated specification for policy poisoning defenses, revocable credentials and raw-payload webhook verification.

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
| Threshold / ownership / fraud / status conflict | Trusted deterministic pre-agent gate | Human queue, zero agent invocations; stop later investigation on new risk |
| Changed-amount retry / split request | Canonical intent args / cumulative exposure | Reject mutation; new intent cannot bypass duplicate or threshold controls |
| Audit tampering / publication failure | Anchor verification / outbox lag | Alert, hold affected actions, recover from trusted ledger and reconcile |

## Audit and crash recovery — planned infrastructure

Use append-only, tamper-evident audit records with restricted write roles and versioned schemas/policies. Link tenant-scoped customer, case, payment, refund-intent and attempt/trace IDs; record actor/approver, exact approval digest, old/new states, sanitized canonical arguments including amount/currency, timestamps, result/error category, provider references and policy/prompt/model versions. Exclude raw PII, credentials and full payment details. Apply access auditing and reviewed retention/deletion controls.

A hash chain detects changes only relative to a trusted reference; it is not immutable against an actor able to rewrite both history and hashes. Where real immutability is required, propose a protected external/WORM anchor with separate administration, verified retention and integrity checks. This infrastructure is not deployed. Reconcile retention/legal-hold requirements before storing immutable audit data.

Commit action state, reservation and an audit/outbox event in one database transaction. A durable transactional outbox publisher retries delivery with stable event IDs and consumer deduplication so action transitions and audit publication do not silently diverge. Alert on publication lag and integrity failure. A crash before dispatch resumes the persisted intent; a crash after dispatch or before local acknowledgement enters reconciliation using the original provider key/refund status before retry. Never infer provider failure from missing local audit delivery. Replay recorded sanitized evidence and events with writes disabled and a simulated provider. Downstream provider semantics still bound guarantees; this is no universal exactly-once claim.

Use bounded exponential backoff with jitter only for classified safe reads or provider-documented idempotent operations: proposed three attempts with 250 ms initial delay, 2 s maximum and a total deadline. Honor rate limits and Retry-After within the deadline. Enforce per-tenant quotas, bounded queues, timeouts and circuit breakers; half-open probes must be safe reads. Durable checkpoints allow partial results and resumable work without resetting action identity.

## Injection, privacy and retention

Validate input shape, query length, identifier formats and allowed filters. Treat all retrieved text as untrusted data separated from system instructions. Use least privilege, allowlists, read-only readers, parameterized SQL and trusted action policy enforcement. Input/output/log privacy and injection scanning adds defense but filtering alone cannot eliminate prompt injection. Test indirect instructions in notes, policies and tool responses.

Minimize PII before model requests and traces; use case-scoped references instead of names, email, addresses or payment credentials. Raw payloads remain encrypted in restricted storage with separate access audit and keys. Redaction failures block model submission. Never store card security codes or payment secrets. Scan generated responses and audit events as well as inputs.

Proposed retention defaults pending business/legal review: raw diagnostic payloads 7 days, minimized evidence 30 days, redacted operational traces 30 days, action/approval audit 365 days. Identity mappings have separate permissions and deletion schedules. Deletion propagates to indices, caches, model-facing stored artifacts and backup expiry; keep a minimal lawful audit record only when required. Document legal holds, access/export requests and deletion verification. Public fixtures must be synthetic and reviewed.

## Risks and owners

Payment owner validates provider idempotency and settlement semantics. Security owner validates tenant isolation and identity-map controls. Support policy owner reviews eligibility and escalation thresholds. Operations owner owns unknown-outcome queues and reconciliation SLOs. Product owner resolves the tradeoff between missed eligible refunds and incorrect payouts using explicit error costs. Unresolved provider outcomes and unsupported policy exceptions always remain human work.
