# Checkpoint: 2026-11-09, codex, T-020 public service limits

- **Agent:** codex
- **Session length:** one session
- **Sprint:** 2
- **Branch(es):** `feat/T-020-service-limits`
- **PR(s):** [#64](https://github.com/velislav088/WildfireBG/pull/64), WIL-46

## Done this session

- WIL-46 / T-020 set In Progress; created missing brief with exact Linear AC.
- Added a 65536-byte received-body cap before JSON parsing/queueing, including
  chunked and misleading Content-Length requests. Oversize uses the existing
  `422 limit_exceeded` envelope and configured CORS headers.
- Added trusted-proxy IP/CIDR configuration, empty by default. X-Forwarded-For
  is used only from a trusted socket peer, walking right-to-left to the first
  untrusted hop. Forged normal/malformed prefixes and direct external headers
  cannot change that client's quota bucket. Documented uvicorn
  `--no-proxy-headers` and private Caddy listener deployment.
- Added that flag to the actual local-stack launcher too, with a failing-then-
  passing test capturing its uvicorn command before child creation.
- Preserved PostgreSQL's atomic hourly quota and schema/service caps. Added
  explicit boundary, no-enqueue, concurrent quota, streamed byte cap and CORS
  tests; exposed Retry-After to web clients.
- Added isolated web tests for existing English and Bulgarian rate_limited and
  limit_exceeded messages, preserving production translations and markup.

## Decisions made or changed

- None. Maintainer explicitly authorized starting before M-04 is decided with
  existing defaults: 30 runs/hour/address, 2000 members and grid dimension 512.
  M-04 may change these numbers. Existing duration maximum remains 1000 steps.

## Contracts touched

- `docs/engine-interface.md`: none
- `docs/api.md`: none
- `config/spread_model.yaml`: none

## Tests and checks

- Tests first: oversized-body regressions returned 202 before implementation;
  trusted proxy test initially shared the proxy's quota instead of client quotas.
  A malformed forged prefix regression then exposed a bucket switch, fixed by
  parsing only as far as the trust boundary.
- API `ruff check .` and `ruff check ../scripts/dev`: passed. Final
  launcher-inclusive `pytest -q`: 120 passed, 3 skipped. Skips
  are opt-in real engine, Windows symlink privilege and Linux shell execution.
  Existing Starlette/httpx deprecation warning remains. Real temporary PostgreSQL
  and fake engine used; no GPU needed.
- Web lint, typecheck, locale check (58 keys), production build: passed.
  Vitest: 37 passed, including four service error cases across both languages.
- Changed web test Prettier check and `git diff --check`: passed.
- Independent review: no remaining security/correctness findings; 17 limit tests
  independently passed. The second README startup example was corrected to
  include the proxy flag. Remote CI follows the push.
- Implementation commit: `31d7b01`. PR #64 is authored by velislav088; WIL-46
  moved In Review. GitHub connector returned 403 for PR creation, so the
  authenticated GitHub CLI created the PR successfully.

## Blockers and open questions

- M-04 remains undecided; provisional defaults are recorded rather than changing
  that maintainer-owned decision. Public deployment must disable uvicorn's own
  proxy rewriting and trust only Caddy's actual socket IP/CIDR.
- Keep WIL-46 In Review until merge and green main CI. This session does not merge.

## Proposals outside scope

- None.

## Next three actions

1. [maintainer] WIL-46 T-020: review the PR after every enabled CI job is green.
2. [maintainer] WIL-46 T-020: merge; verify main CI before marking Done and archiving brief.
3. [maintainer] WIL-31 M-04: confirm public service limits; change provisional
   configuration defaults later if needed without silently changing contracts.

## Notes for the next session

- Worktree: `C:/Users/Gigabyte/Projects/WildfireBG-t020`, based on fresh dec1393.
- Local API checks reuse the main checkout's `api/.venv/Scripts/python.exe`, set
  PYTHONPATH to this worktree's api and PG_BIN to the main checkout's
  `api/.venv/postgres/pgsql/bin`. Temporary clusters use ignored api/.venv paths.
- Web tests use `npm.cmd` on Windows. No existing web files were modified.
