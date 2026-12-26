# Tenant-owned private analysis repository

Private runs live only in ignored runtime/private-investigations.sqlite3, never the public global run directory/export. Tenant ownership derives from authenticated local identity; no tenant argument is accepted. Every list/detail/replay checks current session and source grant, including after revocation. Empty store shows empty state without creating a database. Private writes occur only through explicit CLI, no GET mutation or public-run fallback.

```powershell
python -m copilot.private_runs create --username YOUR_REAL_USERNAME --source cfpb --record 35643349
python -m copilot.private_runs list --username YOUR_REAL_USERNAME
python -m copilot.private_runs show --username YOUR_REAL_USERNAME --run-id YOUR_PRIVATE_RUN_ID
python -m copilot.private_runs replay --username YOUR_REAL_USERNAME --run-id YOUR_PRIVATE_RUN_ID
```

Each command prompts for the existing local account password (never arguments/chat); derives tenant and checks grants. No accounts/tenants are invented. Provision actual identities separately with auth CLI when ready. These are local workspace credentials, not merchant/provider credentials. Private UUIDs identify analyses, not customers or payment intents. Evidence remains genuine public metadata with the same financial gaps.

Authenticated HTTP routes: `/investigations` and `/investigations/PRIVATE_RUN_ID`, read-only/no-store. Wrong tenant, missing run and revoked source return404. No tenant override query accepted. Private detail deliberately shows no global human review notes or source PDF contents. Public preview remains credential-free and cannot look up private run IDs.

Schema: tenant/id composite primary key, source, revision1, source snapshot report/hash and creation time. Opaque UUIDs avoid cross-tenant ID correlation. Atomic inserts; hash-verified read/replay. This slice supports initial immutable-by-application run snapshots only, NOT private invalidation/reattempt/revision editing; public revalidation commands cannot operate on these UUIDs. No optimistic editing or private policy adoption is claimed. Local filesystem/database owner is trusted; encryption-at-rest and enterprise audit/authentication remain unimplemented. Source grants are dataset-level, not proof of payer ownership. No merchant data, payments or policy approvals were added.
