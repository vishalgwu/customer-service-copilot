# Credential-free hosted public snapshot

Public URL: https://vishalgwu.github.io/customer-service-copilot/ . Source pages: cfpb.html, uci.html, treasury.html, policy.html. Relative navigation supports the repository base path. Publication branch is gh-pages; main contains the exporter and tests. Public deployment is not the local authenticated app and has no login/backend endpoint.

GitHub Pages supports public repositories on GitHub Free: [official current documentation](https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages), checked during deployment. No paid service, card, domain or trial is used. Deployment is static; private Python auth/tenant workspace is NOT hosted.

`python -m copilot.export_public` exports into an empty ignored work/public-site directory. Only five dedicated public-preview HTML pages, a file-hash manifest and .nojekyll are allowed. No runtime copy, raw PDF, full policy extraction, auth database, bindings, secrets, tenant identities or human-review notes. Public source rows are genuine existing snapshots, not refreshed or synthetic. Data report dates appear in tables; export timestamp is NOT source retrieval or live freshness. Original retrieval metadata remains documented in source manifests; no aggregate is a merchant case.

The dedicated gh-pages branch contains only that export. Main retains code/docs. Source update requires explicit genuine ingestion, re-export to a new empty directory and reviewed publication. No automation secretly fetches merchant records or private credentials. Unknown/private paths have no backend on Pages. Local private workspace remains session/grant protected.
