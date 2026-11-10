# Dependabot triage, 10 November 2026

T-055 covers the nine dependency pull requests open at the start of this session.
The maintainer requested cleanup of all open pull requests. The existing issue's
competition policy and prerequisite work still determine which updates can land.

| PR | Update | Decision |
| --- | --- | --- |
| #83 | TypeScript 5.9.3 to 7.0.2 | Closed: major toolchain migration deferred; Web and Playwright checks fail. |
| #85 | psycopg floor 3.2 to 3.3.8, below 4 | Held open until T-045 and T-046 land, as required by T-055. |
| #86 | jsdom 26.1.0 to 31.0.0 | Closed: major test-environment migration deferred; Web check fails. |
| #87 | ruff floor 0.9 to 0.17.4, below 1 | Held open until T-045 and T-046 land, as required by T-055. |
| #88 | eslint-plugin-react-hooks 5.2.0 to 7.1.1 | Closed: major lint-toolchain migration deferred despite green checks. |
| #89 | pyproj floor 3.7 to 3.8.0, below 4 | Held open until T-045 and T-046 land, as required by T-055. |
| #90 | GeoTIFF 2.1.3 to 3.0.5 | Closed: major overlay-decoder migration deferred; a future upgrade requires a real browser run. |
| #91 | FastAPI floor 0.115 to 0.162.0, below 1 | Held open until T-045 and T-046 land, as required by T-055. |
| #92 | Node types 22.20.5 to 26.6.6 | Closed: major types migration deferred; CI runs Node 20. |

The five closures have a reason on their GitHub conversation. No dependency code,
version constraints or Dependabot configuration changed in this triage.

The four API pull requests had green applicable checks when inspected. Those old
checks do not authorize a later merge: after T-045 and T-046, update each branch
against the latest main, inspect compatibility and wait for every applicable check
to pass before merging. T-055 remains Todo, with T-045 and T-046 as explicit Linear
blockers. It is not complete while these four pull requests remain open.

The web owner should see these five major-version deferrals at its next session.
Revisit migrations after the competition; no major-upgrade implementation belongs
in this cleanup.
