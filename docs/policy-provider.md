# Company policy, provider lifecycle and reconciliation

Status: consolidated implementation specification only. No provider integration, policy simulator or credential changes have been implemented. Sources were accessed December 16, 2026; access dates do not imply release dates.

## Two different decisions

The proposed company-configurable USD 50 pre-agent gate decides whether investigation may run. It does not establish refund eligibility or waive approval. Unknown amount, disputed/unclear ownership, fraud suspicion, conflicting payment status and unsupported currency/FX go directly to humans without agent invocation. Later risk stops investigation. Trusted requested/candidate amounts and cumulative exposure prevent splitting bypass. Every MVP refund requires application human approval.

Separately, a company-approved versioned policy engine determines eligibility and reason codes: refund window, product/plan exclusions, maximum and partial amounts, cumulative refunded plus reserved balance, currency/region, effective dates, approval roles and exception authority. Applicability (for example which event date determines the applicable version) must follow explicit company-approved rules. Do not invent jurisdiction-specific rules. Missing or ambiguous policy goes to a human; exception authority must itself be explicit and audited.

LLM extraction from documents produces drafts only. Untrusted documents cannot publish or change executable rules. Policy owners approve rules, evidence and applicability. Persist the applicable policy version, evidence and canonical action arguments. If policy changes while approval is pending, recompute applicability and eligibility, invalidate stale approval where material, and obtain a new exact-action approval before submission.

## Policy simulator — proposed product feature

Draft -> dual review (policy owner plus independent authorized reviewer) -> writes-disabled simulation -> approved publication -> monitored version -> rollback/retirement. Before publication, replay reviewed historical or synthetic cases with all payment writes disabled. Compare eligibility/escalation changes, expected exposure, human workload and safety evaluation slices against the current version. Publish only reviewed versions with an audit record and rollback target. Rollback also revalidates pending intents; it cannot undo completed provider effects. Historical records require approved minimization and access controls.

## Application and provider approval

Where the provider/account/API supports it, configure a second provider-side approval rule in addition to the mandatory application approval. Verify actual availability, scopes, reviewers and sandbox behavior before adopting it; no automatic account access is assumed. Denial or expiry blocks the action. Never bypass provider review with another key or replacement refund. Some provider approval flows execute the captured action after approval: reconcile that outcome instead of submitting it again. The Stripe article describes this distinction, not a universal guarantee for all accounts or payment APIs. [Stripe approval design, published October 21, 2026](https://stripe.dev/blog/your-ai-agent-can-move-money-in-stripe).

## Refund lifecycle

Keep policy/eligibility decisions, application approval, provider approval and refund execution as linked but distinct records. Canonical refund execution states:

| State | Permitted next state / condition |
|---|---|
| awaiting_approval | approved after exact approval; expired or canceled by authorized actor |
| approved | submitting after fresh validation; awaiting_approval on material change; canceled/expired before dispatch |
| submitting | submitted on acknowledgment; uncertain on ambiguous response; failed on authoritative rejection; awaiting_approval if provider review is required |
| submitted | pending, succeeded or failed after authoritative status; uncertain if status cannot be established |
| pending | succeeded or failed; uncertain if unresolved beyond deadline; canceled only if provider confirms supported cancellation |
| uncertain | submitted/pending/succeeded/failed only after reconciliation; no blind replacement |
| succeeded / failed / canceled / expired | Terminal for this intent; corrections require reviewed linked records, never silent history rewriting |

Provider-approval records separately track requested, approved, denied, expired and executed outcomes. Denied review leads to a blocked/failed intent with an explicit reason; expiry remains expired. If provider approval returns execution evidence, transition using the authoritative result rather than dispatching again. Validate transitions transactionally and record old/new states. Legacy `executing` maps to submitting; `outcome_unknown` maps to uncertain. “Submitted” means provider acknowledgment, not money credited to the customer's bank. Even provider success does not establish bank posting time. Refunds can remain pending or fail. [Stripe refund behavior](https://docs.stripe.com/refunds).

## Reconciliation service

Verify webhook signatures over the original raw payload before parsing/trusting it, with bounded payload handling and secret rotation. Persist verified events in a durable inbox with provider/account/event-ID deduplication, then acknowledge and process asynchronously. Never assume event ordering. Fetch current authoritative provider state before applying a potentially stale transition. Link provider refund/approval IDs to the original intent. Periodic polling/backfill covers missing events and unresolved/uncertain cases. Bound safe retries, use a dead-letter queue, alert on backlog/aged uncertainty and assign the payments operations owner. Reconciliation never blindly creates a replacement refund. [Stripe webhook guidance](https://docs.stripe.com/webhooks).

Retain the durable application refund ledger and duplicate controls beyond provider idempotency expiry under approved retention rules. Stripe API v1 can remove keys once at least 24 hours old; reuse after removal is a new request. Late retries and timeouts therefore reconcile first. API v1 and v2 have different retry/result semantics: verify the endpoint and API version instead of transferring assumptions. Stable intents, reservations and the audit/outbox remain required; there is no universal exactly-once guarantee. [Stripe idempotency reference](https://docs.stripe.com/api/idempotent_requests).

## Restricted identities

Investigation has read-only permissions; execution has separate restricted, revocable authority held by the gateway. Use brokered/task-scoped credentials where feasible, runtime authorization and narrowly scoped identities. Keep secrets outside prompts, logs and evidence. Revocation blocks new dispatch and triggers controlled reconciliation using separately authorized credentials. Current Stripe MCP guidance says full-access secret keys and non-agent restricted keys cease to be accepted January 11, 2027; use OAuth or agent API keys as appropriate, with tested scopes. This project changes no global MCP or account configuration. [Stripe MCP authentication](https://docs.stripe.com/mcp).

## Sources and date discipline

The dated [Stripe article](https://stripe.dev/blog/your-ai-agent-can-move-money-in-stripe) is October 21, 2026, not a newly released December article. [ASD/ACSC guidance](https://www.cyber.gov.au/publication/careful-adoption-of-agentic-ai-services) was published May 1, 2026 and last reviewed December 11, 2026; it informs scoped identities and runtime controls. [OpenAI guardrails and human review](https://developers.openai.com/api/docs/guides/agents/guardrails-approvals) informs the separation of validation and approval. Undated documentation above is current as accessed, not claimed newly launched. The [Stripe Developers talk](https://www.youtube.com/watch?v=KXdvdwOTrMc) is supplementary context; its date/description were not independently readable in this pass, so it is not the basis for provider guarantees.
