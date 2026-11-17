# Dependabot triage: T-055, 17 November 2026

The five web majors were closed with reasons on 10 November; this session checked
their live state and comments. The four remaining API proposals only raise floors
under existing upper caps. Their stale individual PRs are replaced by one task
branch from current main, to satisfy the sprint's one-task/one-PR rule.

| PR | Update | Decision |
|---|---|---|
| #83 | TypeScript 5.9.3 → 7.0.2 | Already closed: major toolchain migration with failing web/browser checks; defer. |
| #85 | psycopg ≥3.2 → ≥3.3.8, <4 retained | Apply in this reviewed replacement; close original as superseded only after merge. |
| #86 | jsdom 26.1.0 → 31.0.0 | Already closed: major test-environment migration with failing web checks; defer. |
| #87 | Ruff ≥0.9 → ≥0.17.4, <1 retained | Apply in this reviewed replacement; close original as superseded only after merge. |
| #88 | react-hooks plugin 5.2.0 → 7.1.1 | Already closed: coordinated major lint migration deferred even though old CI passed. |
| #89 | pyproj ≥3.7 → ≥3.8.0, <4 retained | Apply in this reviewed replacement; close original as superseded only after merge. |
| #90 | GeoTIFF 2.1.3 → 3.0.5 | Already closed: major overlay decoder upgrade requires separate real-browser evidence; defer. |
| #91 | FastAPI ≥0.115 → ≥0.162.0, <1 retained | Apply in this reviewed replacement; close original as superseded only after merge. |
| #92 | Node types 22.20.5 → 26.6.6 | Already closed: major types upgrade mismatches Node 20 CI; defer. |

## Compatibility reviewed

- [Psycopg release notes](https://www.psycopg.org/psycopg3/docs/news.html): 3.3.8
  reverts a binary-wheel SSL-directory change that could load incompatible system
  OpenSSL configuration. It also corrects Linux wheel size. Keep the <4 cap.
- [pyproj 3.8.0 release](https://github.com/pyproj4/pyproj/releases/tag/3.8.0): its
  Python minimum is 3.12, matching this project, and wheels bundle PROJ 9.8.1.
  Existing coordinate and raster-bound tests are the local compatibility checks.
- [FastAPI release notes](https://fastapi.tiangolo.com/release-notes/): the 0.162.0
  breaking change concerns omitted boolean form-field defaults. Current API
  requests use JSON models, not forms; existing request/response/OpenAPI contract
  tests must pass. This is not a promise about a future operator login form.
- [Ruff 0.17.4 release](https://github.com/astral-sh/ruff/releases/tag/0.17.4):
  reviewed fix/parser changes. Existing configured E/F/I/UP lint and formatting
  checks run at this exact floor; no new lint rules or bulk reformat are added.

No major web update or Dependabot configuration change is included. Raising
minimum versions does not pin all resolved dependencies or replace security
advisory review. T-079/T-077 separately own public-readiness/security checks.

## Validation and completion

Use an isolated environment with exact proposed floors: FastAPI 0.162.0,
psycopg and binary 3.3.8, pyproj 3.8.0, Ruff 0.17.4. Run full API lint, formatting,
PostgreSQL-backed tests and pip dependency consistency. Hosted CI independently
checks the current-main task branch on Python 3.12 with normal dependency
resolution. Local Python is 3.14.6; do not confuse it with that CI environment.

Require Claude Code's independent review and green checks on the final head.
Rebase onto latest main before any integration push. After merging, close the
four superseded originals with a link to the replacement and verify main CI.
Until then, this note records decisions, not completed merges. Keep the issue
open if any original remains unresolved or final main checks are not green.
