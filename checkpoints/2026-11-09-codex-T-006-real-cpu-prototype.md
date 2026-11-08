# Checkpoint: 2026-11-09, codex, T-006 real CPU prototype

- **Agent:** codex
- **Session length:** adapter, real-engine integration, browser QA and review
- **Sprint:** 1
- **Branch(es):** `feat/T-006-real-engine-adapter`
- **PR(s):** this branch's PR; T-007 merged as #28, issue #14 closed

## Done this session

- T-006 gates met: T-001 #18, T-002 #19 and T-004 #20 merged.
- Implemented SubprocessEngine and wired it into the API and worker. Strict argv,
  no shell, configured fixed cwd, allowlisted environment, private request/log
  siblings outside empty output, and kill/wait on timeout (default 120 seconds).
- Exits 2/3/5 and unknown failures map to engine_error; 4 to limit_exceeded. Exit 2
  logs engine_validation_bug. Original engine error names stay in private logs.
- Lease duration exceeds configured timeout by at least 30 seconds, with existing
  fencing and attempt isolation. Health discovers the actual binary version.
- Registry validates manifest dimensions/CRS against fuel.tif and uses its affine
  transform for WGS84 ignition conversion. No model parameters enter API code.
- Moved T-007's merged brief to done after green CI and actual real-engine overlay.
- Independent review found no important issues in process isolation, paths,
  private logs, timeouts, lease fencing or test quality.

## Decisions made or changed

- No new ADR. Implements the approved exit-code clarification and T-006 mapping.
- The new environment example is api/.env.example, keeping changes within the
  user's API ownership boundary; root .env.example was not edited.
- Claude Code merged engine 0.2.0 / counter-based RNG while this task ran. Updated
  from main, rebuilt the current CPU binary and repeated actual integration and
  browser checks; do not report the earlier 0.1.0 run as the final engine check.

## Contracts touched

- `docs/engine-interface.md`: none by this task.
- `docs/api.md`: none by this task; upstream approved clarifications read from main.
- `config/spread_model.yaml`: none by this task. Prototype uses the upstream
  0.2-provisional config unchanged.

## Tests and checks

- Required pre-push checks: ruff check . passes; pytest -q passes with 47 tests
  and one opt-in engine test skipped (no real binary/GPU needed by unit suite).
- Opt-in pytest -q -m engine: 1 passed, 47 deselected, actual engine 0.2.0,
  commit b3ac3f5, PostgreSQL 16.6, Windows/MSVC 14.51. Unit Python is 3.14.6;
  CI targets Python 3.12.
- One upstream Starlette httpx TestClient deprecation warning remains.
- Regressions observed failing before implementation/fixes: absent adapter,
  inconsistent manifest/raster acceptance and missing private native-error log.
- Actual browser run: run_f024d33b6173448d8d795e7c661691de, succeeded, device cpu,
  engine 0.2.0 / b3ac3f5, 500 members, max_steps 400, wind 6 m/s toward 225 degrees.
  Click converted to row 6 / col 3. Engine runtime 23 ms; served float32 TIFF
  16,670 bytes; decoded 64x64 image displayed. No browser page errors.
- Mobile repeated layout check: scrollWidth=innerWidth=360. Actual desktop and
  mobile screenshots saved under api/.venv/browser-qa/real-engine-*.png and inspected.
- Told the maintainer in chat immediately when the first real CPU overlay worked,
  then reported the repeat against engine 0.2.0.
- CI API/repository/web/engine checks must be green before merge.

### Acceptance evidence

| T-006 criterion | Test or recorded check |
| --- | --- |
| Real 64x64 request succeeds and valid TIFF is served | test_real_cpu_engine_http_lifecycle; actual browser run above and its CPU manifest |
| Every exit mapping, with executable stubs | test_stub_exit_mapping at 0/2/3/4/5, plus validation-bug log and private landscape_error assertion |
| Timeout default, killing and failed status | test_timeout_setting_defaults_to_120; test_stub_timeout_kills_process asserts actual child poll() is terminated and API engine_error |
| Server/config-derived paths and argv | test_cli_uses_only_configured_paths_and_generated_ids asserts argv, empty output, JSON schema, fixed cwd, no inherited secret and private stderr |
| Spatial conversion, outside/non-burnable errors | test_landscape_errors; lifecycle row/col assertion; test_manifest_grid_must_match_the_fuel_raster; real centre-cell integration |
| Marked real integration skips without env | @pytest.mark.engine and skipif WILDFIRE_ENGINE_BIN unset; 47 passed/1 skipped without env; 1 passed with env |
| Ruff, pytest and API CI | required checks above; verify CI before merge |

## Blockers and open questions

- No prototype blocker: real browser → API → PostgreSQL worker → CPU CLI → TIFF →
  probability overlay works. Next queue item T-009 still has no approved brief.

## Proposals outside scope

- Retain T-007's proposal to add landscape bounds in a future approved contract
  change. No extent workaround implemented. Origin corner was confirmed in chat.

## Next three actions

1. [codex] T-009: after T-006 CI/merge, move its brief to done, reread the queue and
   check for the approved Playwright click-to-overlay brief. If still absent, stop.
2. [maintainer] T-009: supply the missing brief so the next Codex item can start.
3. [codex] T-009: once the brief exists, implement its criteria on a fresh branch
   from current main. Do not infer scope from the task title alone.

## Notes for the next session

- Prototype is running locally at http://127.0.0.1:5173 (web) and :8000 (API).
  Vite uses ignored web/.env.local with VITE_API_BASE_URL=http://127.0.0.1:8000.
- The small synthetic tile is near 41.96810 N, 24.59810 E; zoom in to click there.
  It is artificial terrain at an arbitrary map position, not Bulgarian source data.
- Isolated development PostgreSQL listens on 127.0.0.1:52307, data under ignored
  api/.venv/prototype-postgres; no existing database was repurposed.
- Temporary API/worker helper is api/.venv/prototype_server.py; server PID 33784.
  It runs production app/queue/adapter code with a development worker thread.
  Normal separate-process commands are documented in api/README.md.
- CPU binary: api/.venv/engine-build/Release/wildfire-sim.exe, refreshed from the
  current build in api/.venv/engine-current (engine 0.2.0, b3ac3f5).
- Real-browser evidence and screenshots are ignored local test artifacts in
  api/.venv/browser-qa/; no executable, large data or runtime output was committed.
