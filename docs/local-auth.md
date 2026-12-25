# Local authenticated dataset access

No runtime demo accounts, tenants or grants are created. Default deny. Existing public source records remain unassigned. Trusted local operator provisions real identities, using interactive passwords (minimum14 characters):

```powershell
python -m copilot.auth status
python -m copilot.auth create-user --username YOUR_REAL_USERNAME --tenant YOUR_REAL_TENANT_ID
python -m copilot.auth grant --tenant YOUR_REAL_TENANT_ID --source cfpb
python -m copilot.auth grant --tenant YOUR_REAL_TENANT_ID --source uci
python -m copilot.auth grant --tenant YOUR_REAL_TENANT_ID --source treasury
python -m copilot.auth grant --tenant YOUR_REAL_TENANT_ID --source policy
python -m copilot.workspace --port 8767
```

Open http://127.0.0.1:8767/login. Never put passwords in arguments/Git. Dataset-level grants explicitly share the complete bounded dataset and its associated metadata; they are not per-record ownership. Assign only genuinely authorized datasets. Two tenants can share a public dataset only by separate explicit grants. Policy grant shares the existing global source-review reference; it does not create tenant-specific adopted policy. Full quality dashboard requires all four grants to avoid global metadata/history leakage; partial users see only assigned links. Unknown/unassigned source details return404. Tenant derives from session, not query/header claims.

Runtime registry ignored: runtime/auth.sqlite3. Passwords use salted PBKDF2-HMAC-SHA256600000 iterations; sessions random32-byte tokens, stored hashed, expire after1hour, revoked by logout or `python -m copilot.auth revoke-user --username YOUR_REAL_USERNAME`. Server restart invalidates sessions. Login/logout require exact loopback Host/Origin and double-submit CSRF; five login attempts per5minutes per loopback address. Cookies HttpOnly/SameSiteStrict; **HTTP localhost development only, no Secure cookie/TLS deployment support**. Do not forward/expose this port. Local operator/filesystem remains trusted. No enterprise SSO, roles beyond local operator, password-reset command, TLS or production hardening is claimed. To change a password use future reviewed admin functionality; do not manually paste hashes.

The login/session-controls page has a CSRF-protected logout button. revoke-user invalidates existing sessions only; it does not disable the account or prevent a new login. Source/review data routes remain GET/HEAD-only. Authentication/session writes are separate from data ingestion. Source SQL remains read-only, no provider/account setup or money actions. Login does not establish payer ownership or make IKEA policy applicable.
