# Checkpoint: 2026-12-02, claude, T-077 security audit and hardening

- **Agent:** claude
- **Session length:** about 6 hours over 2 and 3 December, with a break for the usage reset
- **Sprint:** 3
- **Branch(es):** `feat/T-077-security-hardening`
- **PR(s):** #188

## Done this session

- T-077 (WIL-111): an audit of every public route, the proxy and the containers, written up in
  `docs/security.md`: a one-slide summary, the threat table (attack, what we do, where, how it is
  tested), the findings ranked, the client address behind the Funnel, limits, headers, data
  protection, the dependency audit, container settings and the known gaps.
- Caddy (`deploy/Caddyfile`): security headers on every response (CSP per kind of path, no
  framing, `nosniff`, referrer and permissions policies, COOP, no `Server`), HSTS only on the
  Funnel listener, immutable caching for `/assets/*` and `no-cache` for pages, read timeouts,
  proxy timeouts, a 1 MB body cap and `/.vite` hidden.
- API: a per-client request budget (1,800 a minute, `429` with `Retry-After`, before any
  handler), a queue cap (100 queued runs, then `503` with `Retry-After: 60`), IPv6 clients counted
  by `/64`, and client addresses replaced with `forgotten` 24 hours after a run ends (workers'
  retention sweep). New settings in `settings.py`, both env examples and `api/README.md`.
- Compose: API, CPU worker and Caddy run with no capabilities, `no-new-privileges` and read-only
  images; `landscapes` keeps only `CHOWN`, `DAC_OVERRIDE` and `FOWNER`. The run budget can be
  raised in `deploy/.env` without editing Compose. PostgreSQL is unchanged.
- Web: the wind arrow turned with an inline style, which the CSP refuses; it now uses an SVG
  `transform` attribute. `web/index.html` changed only in a comment.
- Tests: `api/tests/test_security.py` (13 definitions), one worker-role test, seven
  `SecurityConfigurationTests` in `deploy/test_deployment.py`, `web/e2e/csp.e2e.ts` (the app
  under the production policy in Chromium), `deploy/check_headers.py` and a body-limit and
  container check in the CI deploy job, and a new CI job **Dependency audit**.
- `deploy/check_proxy.py` now expects the `/64` key for its IPv6 Funnel client.
- ADR-0028: the contract wording for the client key, the request limit and the queue cap.
  Accepted by the maintainer on 3 December (relayed by the manager); its text is now in the
  Conventions of `docs/api.md`.
- Review fixes of 3 December (independent review of #188): the queue cap is now atomic across
  clients (one advisory lock with two integer keys, taken after the per-client lock, around the
  count and the insert); the address sweep counts 24 hours from `finished_at`, not `created_at`;
  `docs/security.md` says what is true for both. Changes stay inside `submit()` and
  `forget_client_addresses()`, because another branch changes `claim()` and `requeue_expired()`.
- Q&A entries 29c-29f in `docs/presentation/qa.md`; `SECURITY.md`, `docs/deployment-operations.md`
  and `docs/submission/readiness.md` point at the new page. No deck slide was added: the deck's
  slide files belong to the deck builder, and `docs/security.md` opens with the slide text.

## Decisions made or changed

- ADR-0028: accepted by the maintainer on 3 December 2026 (contract freeze of 27 November).

## Contracts touched

- `docs/engine-interface.md`: none
- `docs/api.md`: three Conventions bullets from ADR-0028 (client key, request limit, queue cap).
  No new status or error code.
- `config/spread_model.yaml`: none

## Tests and checks

- `pytest` in `api/` against PostgreSQL 16: 278 passed, 3 skipped before the review fixes; see
  the PR for the run after them. `ruff check .`: clean.
- `test_queue_cap_holds_for_simultaneous_clients` (99 of 100 queued, eight clients at once, a
  half-second insert trigger): 3 of 3 runs fail without the shared lock (all eight accepted) and
  3 of 3 pass with it. The sweep test fails when the sweep measures from `created_at`.
- `python -m unittest discover -s deploy -p 'test_*.py'`: 34 tests, OK (2 skipped). Each new
  Caddyfile test was checked by breaking the file on purpose (hash, HSTS on port 80, a deletion in
  the header block, no strict trust, a 100 MB body cap): each failed exactly its test.
- Web: lint, locales, tokens, typecheck and Vitest (202) pass. Playwright against the local Caddy
  on a private port: 111 passed; the 2 failures are `sheet.e2e.ts` asserting port 4173 in the URL.
  `csp.e2e.ts` fails with main's wind arrow and passes with the fix.
- Local real stack (Caddy 2.11.9, the API, the CPU worker and the real engine on Windows): the
  header check passes on both listeners; Chromium shows no CSP violation or console error on home,
  `/cluster`, `/map` with a real run, `/docs` and `/redoc`; a 2 MB body gets `413`; forged and
  proxied addresses are stored as expected (`198.51.100.78` from a two-hop header on the Funnel
  listener, `2001:db8:abcd:12::/64`, `127.0.0.1` for a forged header on port 80).
- `pip-audit ./api`: no known vulnerabilities. `npm audit --omit=dev`: 1 moderate (i18next).
- `python scripts/docs/testing_evidence.py` regenerated `docs/testing.md`.
- Docker was not running on this machine, so the Compose hardening is proven only by the CI deploy
  job.

## Blockers and open questions

- nftables rules for the Funnel port are still not loaded (needs root on the homelab).

## Proposals outside scope

- A separate PostgreSQL role for the API instead of the database owner.
- i18next 24 to a version with the fix for GHSA-6jcc-5g8w-32mx (major update, web lane).
- Add the guide pages of #187 to `web/e2e/csp.e2e.ts` once they merge.

## Next three actions

1. [manager] [WIL-111 T-077] Review and merge; deploy on the homelab and run the checks in
   `docs/security.md` ("Verify a deployment" and the client-address query).
2. [maintainer] [WIL-111 T-077] Load the nftables rules for the Funnel port (needs root).
3. [manager] [T-087] Set `WILDFIRE_RATE_LIMIT_PER_HOUR=120` in `deploy/.env` for the judging week.

## Notes for the next session

- `check:budget` reports the map page at 125.0 KiB against 125 KiB on main already, with or without
  this branch (the wind arrow change is a few bytes). It is not a CI step.
- HSTS is sent for one year on the Funnel host name. To withdraw it, serve `max-age=0` over HTTPS
  for a while first.
