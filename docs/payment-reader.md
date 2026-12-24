# GET-only merchant reader: implemented, live blocked

No restricted live credential is configured in this task. No merchant records were accessed, no account configured, no money moved and no synthetic transactions created. This is a conservative read prototype, not a complete authenticated ownership connector. Existing UUID/intent rules remain in `decisions.py`.

Public CFPB/UCI data is free to read but cannot establish payer ownership. Actual merchant records require the user's existing authorized account. [Stripe restricted keys](https://docs.stripe.com/keys) permit limited permissions; use read access to the account, charges and refunds required here. No paid service was used and no claim is made that all provider activity is free. [Charge retrieval](https://docs.stripe.com/api/charges/retrieve) and [refund listing](https://docs.stripe.com/api/refunds/list) are the implemented reads. Current docs checked during this task. Keys never go in CLI arguments or committed files. Key scopes cannot be reliably introspected: GET-only enforcement supplements the required restricted permissions.

```powershell
python -m copilot.payments capabilities
# Set STRIPE_READ_ONLY_API_KEY securely in this process using your approved secret manager.
# Do not paste it into chat, scripts, Git or shell history.
python -m copilot.payments read --binding runtime/ownership-binding.json --payment YOUR_AUTHORIZED_CHARGE_ID
python -m unittest discover -s tests -v
```

The local administrator-provisioned binding must contain tenant, customer_uuid, account_id, provider_customer_id, payment_id and environment (`live`). No example payment/customer records are invented. A future authenticated backend must attest this mapping: local file contents alone NEVER clear ownership. Missing bindings, wrong payment/customer/account/environment fail closed. Connected-account delegation is unsupported; no Stripe-Account caller override is accepted. Request only a specifically authorized charge, not an account-wide crawl.

The reader uses a fixed official HTTPS host, explicit GET endpoint allowlist, rejected redirects, 10-second socket timeout, bounded retries and maximum five refund pages of 20. Long Retry-After returns unavailable rather than retrying early. No raw payload/cache is saved; output omits names, email, card details and raw provider/customer IDs. Incomplete pagination is unknown, not empty. Successful and pending refund amounts are separate; provider pending totals must be matched by provider references to app reservations before future integration to avoid double-counting. No reconciliation clearance is claimed here.

Captured amount and charge success are NOT bank payout settlement. The reader deliberately leaves settlement, authenticated ownership, exact refund request, cumulative exposure, fraud clearance and approved applicable policy unresolved. It invokes the existing USD50 gate and routes human. No cache becomes current financial evidence. Every future refund requires human approval; read access never authorizes execution. Happy-path live coverage, authenticated mapping persistence, dispute/risk ingestion, reservation reconciliation, freshness enforcement and company policy checks remain blocked/planned. Existing public policies do not apply to an unrelated merchant.
