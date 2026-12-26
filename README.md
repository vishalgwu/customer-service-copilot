# Customer Service Copilot

An evidence-first design for resolving payment complaints across disconnected operational systems.

**Status: first local CFPB metadata ingestion slice implemented; refund application remains planned.** No agents, payment actions, company policy execution, VM integration or production deployment exist. All product targets below remain proposed, not measured achievements.

## Run the first slice

[Tenant-owned private investigations](docs/private-investigations.md): authenticated CLI create/list/show/replay, private read-only UI, fresh grant checks and storage isolated from public export.

[Read-only investigation workflow](docs/investigation.md): real public source IDs, deterministic five-step briefs, field citations, missing evidence and hash-bound replay. No invented customer cases or refund actions.

**[Open the public reviewer preview — no login](https://vishalgwu.github.io/customer-service-copilot/)**. Hosted static genuine-data snapshot; private tenant app and review records are not deployed.

[Public deployment architecture and data boundaries](docs/public-deployment.md): static reviewer snapshot only; private tenant application is never uploaded.

**Hiring-manager review without credentials:** launch `python -m copilot.workspace --port 8767`, open http://127.0.0.1:8767/preview. [Public preview and access lifecycle](docs/reviewer-preview.md). Private tenant routes still require real locally provisioned accounts and grants.

[Local authenticated dataset access](docs/local-auth.md) now gates HTTP workspace routes. No default users/tenants/grants; provision real identities locally before viewing data.

[Readable dashboard and source drilldowns](docs/source-explorer.md): `/quality`, `/source/cfpb`, `/source/uci`, `/source/treasury`; bounded lists/details with real provenance and explicit evidence limitations.

[Evidence-quality dashboard](docs/quality-dashboard.md): `/quality` shows actual source ages, missing fields, available attempt history and policy citation links without triggering ingestion.

[Human policy review workflow](docs/human-review.md): local template, citation/scope/date blockers and self-attributed history; rules remain disabled even after local review.

[Local read-only workspace](docs/workspace.md): `python -m copilot.workspace --port 8765`, then open http://127.0.0.1:8765. Full policy page context and separate real source records; no payment actions.

[Policy ingestion with page citations and missing-evidence report](docs/policy-ingestion.md): eight disabled draft candidates from the genuine five-page IKEA Australia PDF, for human review only.

[Treasury aggregate refund statistics](docs/treasury-source.md): genuine five-row official API sample and separate read-only connector. Iowa CSV remains 403; Treasury totals are not merchant payment evidence.

[Iowa source availability investigation](docs/iowa-availability.md): official reads returned HTTP 403; zero rows downloaded and no integrated Iowa connector claimed.

[GET-only merchant payment reader](docs/payment-reader.md): implemented with conservative ownership checks; live verification blocked by missing restricted credentials. No provider writes or synthetic transactions.

Next local slice: [genuine public policies/invoice data and deterministic decisions](docs/public-sources.md). Real incomplete GBP invoice evidence routes human; eligible USD routing is unit-tested only. No public source records are linked to customers or executable merchant policies.

[Run the human-queue report and review required real evidence](docs/data-readiness.md): `python -m copilot.sources queue --limit 5`.

Python 3.10+, standard library only; no accounts, credentials or paid services required. From this repository:

```powershell
python -m copilot fetch --limit 5
python -m copilot status
python -m copilot list --limit 2
python -m copilot fetch --limit 5 --simulate-failure
python -m unittest discover -s tests -v
```

The CLI stores minimized public metadata in ignored local SQLite and reports live/stale-cache/unavailable status. CFPB categories do not establish refund truth or customer identity. See [ingestion quickstart and verified fields](docs/ingestion.md). VM work is deferred.

## The case

A customer says, “I was charged twice,” while the account screen says payment failed. Neither statement alone proves a duplicate settlement. The copilot gathers payment-provider facts, SQL transactions and aggregates, VM service/event logs, and local refund policies, runbooks, and unstructured support notes. It distinguishes authorization holds, successful settlements, retries, already-refunded charges, and genuinely separate purchases before proposing a response.

The intended result is a cited diagnosis and, when appropriate, an exact refund proposal for a human to approve. Deterministic services own arithmetic, eligibility, permissions, and execution. The model never becomes the payment authority.

## Architecture

```mermaid
flowchart TD
    A[Complaint and authenticated operator] --> B[Validate input / tenant and role authorization]
    B --> C[Durable workflow: mandatory DAG]
    C --> P[Payment API reader]
    C --> S[SQL reader and aggregates]
    C --> L[VM event and service log reader]
    C --> D[Policy / runbook / notes reader]
    P --> N[Normalize / deduplicate / provenance / freshness]
    S --> N
    L --> N
    D --> N
    N --> R[PII minimization and bounded evidence context]
    R --> F{Deterministic pre-agent gate}
    F -->|Above USD 50 / unknown / ownership or risk flags| J[Human queue: no agent invocation]
    F -->|USD 50 or less and eligible| I[One bounded investigation agent]
    I -->|New threshold or risk flag| J
    I --> V[Evidence validation and deterministic policy engine]
    V --> E[Escalate or grounded diagnosis]
    V --> H[Exact-action human approval / approved policy version]
    H --> G[Revalidate and action gateway]
    G --> X[Payment API / second provider approval where supported]
    X --> Q[Durable webhook inbox / polling reconciliation]
    Q --> T[Durable result and transactional audit outbox]
    T --> U[Append-only tamper-evident audit / proposed WORM anchor]
```

Readers run independently in parallel after access control. A fixed DAG guarantees required retrieval, validation, and approval steps. One investigation agent can choose an additional allowlisted read when evidence determines the next question. Unrestricted ReAct makes mandatory controls harder to guarantee; multiple agents add coordination, context duplication, latency, and cost without independent roles that justify them here.

Before invoking the investigation agent, trusted structured payment, amount and ownership records feed a deterministic gate. The proposed company-configurable threshold is USD 50 (5,000 minor units): above it, unknown amounts, disputed/unclear ownership, suspected fraud or conflicting payment status go directly to a human queue without agent invocation. Non-USD/FX ambiguity also escalates until explicit policy exists. The gate checks trusted requested/candidate refund amounts and cumulative exposure to prevent splitting. Later risk or threshold changes stop the agent and escalate. **Every MVP refund still requires exact-action human approval.** This gate is planned, not implemented or validated.

Customer UUID, case UUID, original payment ID, durable refund-intent UUID and attempt/trace IDs serve different purposes. A stable provider idempotency key follows the persisted refund intent across retries; it is never keyed solely on customer UUID plus amount. Canonical amount/currency arguments, atomic reservations and cumulative balance limits protect execution. See the [refund and audit protocol](docs/safety.md) for reconciliation and append-only audit guarantees and limitations.

## Read the design

Start with the [master plan and documentation index](docs/index.md) for the complete workflow, goals, status and prioritized delivery sequence.

| Document | Purpose |
|---|---|
| [Implemented CFPB ingestion](docs/ingestion.md) | Runnable commands, actual API fields, retry/fallback and limitations |
| [Architecture and contracts](docs/architecture.md) | Boundaries, evidence schema, state, routing and decisions |
| [Safety and reliability](docs/safety.md) | Refund protocol, failure matrix, privacy and threats |
| [Policy and provider lifecycle](docs/policy-provider.md) | Company rules, policy simulator, dual approval and reconciliation |
| [Evaluation and operations](docs/evaluation-operations.md) | Dataset, metrics, deployment, rollout and monitoring |
| [Roadmap and demo](docs/roadmap-demo.md) | Implementation milestones and reviewable acceptance criteria |

## Scope and assumptions

The source map explicitly covers SQL Server, trusted payment API records, bounded VM logs and versioned policy PDFs with extraction/OCR and page citations. Optional PostgreSQL pgvector is a proposed interpretation of the ambiguous “PJ vectors” reference for redacted semantic retrieval; it never determines amounts or executable policy applicability. Pilot one connector per source and one company's policy, then extend the reviewed contracts as needs emerge.

Final blueprint adds company-approved executable policies distinct from the escalation threshold, a writes-disabled policy simulator with dual review/publication/rollback, provider-side approval where verified available, and explicit asynchronous refund states. Proposed targets: p95 intake acknowledgment <=1s, ordinary brief <=15s, complex investigation stops/escalates at 60s, provider submission acknowledgment/status response p95 <=5s under normal availability, excluding human wait and bank settlement. Ordinary model budget USD 0.10 excludes infrastructure. Provisional recommendation precision >=95% must be reported with recall, coverage and confidence intervals. These are unmeasured targets; zero observed safety failures in a defined suite is not a guarantee.

Start with one tenant, one currency per action, one payment provider, and synthetic cases. Multi-tenant isolation remains mandatory in the design and test plan. Initial mode is read-only shadow, then human-approved copilot. Selective autonomy requires separately reviewed scope and evidence. Chargebacks, fraud adjudication, currency conversion and ambiguous customer identity escalate. Provider semantics, legal retention duties, traffic and business refund limits require stakeholder confirmation before implementation.

## Design provenance

Original synthesis informed by a privately supplied decomposition guide: foundational workflow design, support/incident patterns, and production/evaluation checklists. The source PDF, personal interview details and chat transcript are deliberately excluded. This repository documents engineering choices; it does not reproduce the guide or claim empirical results.
