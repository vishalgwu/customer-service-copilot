# Credential-free public reviewer preview

```powershell
python -m copilot.workspace --port 8767
```

Open http://127.0.0.1:8767/preview. No credentials, shared demo accounts or invented tenants. This is local, not a deployed public website; reviewers clone/run the repository and ingest genuine sources as documented if snapshots are absent. Empty sources show zero rows. Preview has strict field schemas over fixed public connector namespaces only. Do not import private data into those public tables. Private merchant/source connectors must use separate storage, never these public registries.

Preview includes genuine CFPB metadata, historical UCI invoice-line facts (CC BY4 attribution: Chen,D., Online Retail II, DOI10.24432/C5CG6D) and Treasury rounded-million aggregates. Source markers are checked; UCI additionally requires its rights manifest. No user/session/tenant registry, private review notes, human attribution or business adoption state is read. Policy preview contains minimal paraphrases and the publisher URL, not protected full PDF text or private review packages. Private `/source`, `/quality`, `/policy` remain login/grant protected. Preview does not imply ownership or refund eligibility. No data refresh occurs on view.

## Operator-only access lifecycle

```powershell
python -m copilot.auth revoke-grant --tenant YOUR_TENANT_ID --source cfpb
python -m copilot.auth disable-user --username YOUR_USERNAME
python -m copilot.auth enable-user --username YOUR_USERNAME
python -m copilot.auth reset-password --username YOUR_USERNAME
python -m copilot.auth revoke-user --username YOUR_USERNAME
```

Reset uses interactive getpass confirmation, fresh salt and password hash; no plaintext password is stored or printed. Reset preserves disabled status. Disable blocks login and revokes sessions; enable does not restore sessions. Missing users fail rather than being created. Grant revocation takes effect on the next request because grants are re-read. `revoke-user` remains session-only revocation. These trusted filesystem-operator commands are not public admin endpoints. No email reset, enterprise audit identity, public deployment or TLS is implemented. Local HTTP only, do not forward private ports.

Source snapshots and auth/review runtime files remain ignored by Git. Test principals are temporary isolated security fixtures, not runtime accounts or customer datasets. No payments or generated data were introduced.
