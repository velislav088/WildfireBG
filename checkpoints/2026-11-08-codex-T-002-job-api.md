# Checkpoint: 2026-11-08, codex, T-002 job API

- **Agent:** codex
- **Session length:** implementation and independent review
- **Sprint:** 0
- **Branch(es):** `feat/T-002-job-api-skeleton`
- **PR(s):** this branch's PR; separate CI repair merged as #17

## Done this session

- Implemented T-002: all HTTP routes, strict Pydantic validation, WGS84-to-cell
  conversion, server seeds, PostgreSQL migration/queue, leased worker, per-client
  transactional rate limits, and run-id-based output serving.
- FakeEngine is confined to tests. Production's unavailable adapter reports
  service_unavailable on health and engine_error for attempted jobs until T-006.
- Independent review fixed UTC timestamps, stable errors for malformed operator
  manifests, and migration packaging in non-editable wheels.

## Decisions made or changed

- Ruling: maintainer delegated the exit-3 mismatch decision. Use the existing HTTP
  `engine_error` code, without adding an undocumented code or editing contracts.
  Reconcile engine-interface.md's `landscape_error` in a future approved contract task.
- Test fixtures start a disposable real PostgreSQL cluster, or use an explicitly
  configured test database; no simulated SQL locking and no engine binary/GPU.
- Result origin is the north-west outer corner, matching the T-007 brief's explicit
  assumption. The lifecycle test verifies this against the raster transform.

## Contracts touched

- `docs/engine-interface.md`: none; exit-3 discrepancy remains recorded above.
- `docs/api.md`: none.
- `config/spread_model.yaml`: none.

## Tests and checks

- `cd api; ruff check .; pytest -q`: ruff passes, 38 tests pass on Windows,
  Python 3.14.6 and PostgreSQL 16.6. CI targets Python 3.12.
- Local pytest uses a fresh basetemp/cache under ignored .venv because the Windows
  sandbox and user process cannot share the default pytest temp directory safely.
- One upstream Starlette warning: httpx TestClient is deprecated in favor of httpx2.
- Built wheel with pip wheel --no-deps --no-build-isolation and verified it includes
  wildfirebg_api/migrations/0001_init.sql.
- Initial tests failed before implementation. UTC and malformed-manifest review
  regressions were observed failing before fixes; full suite is now green.
- CI API result must be checked on this PR before merge.

### Acceptance evidence

| Brief criterion | Evidence |
| --- | --- |
| Seven routes and response behavior | test_lifecycle_files_and_server_seed, test_contract |
| Stable error envelope and every code | test_limits, test_strict_invalid_requests, test_landscape_errors, test_missing_run_and_traversal, test_rate_limit, test_fake_engine_errors, test_health_engine_unavailable, test_database_unavailable |
| Caps and unknown fields | test_limits, test_strict_invalid_requests, test_nonfinite_input |
| Ignition conversion and invalid cells | lifecycle test asserts row 1/col 1; test_landscape_errors checks outside and non-burnable |
| Server seed and development override | test_lifecycle_files_and_server_seed, test_seed_environment_policy |
| SKIP LOCKED concurrent claimers | test_two_concurrent_claimers_claim_each_run_once, actual PostgreSQL |
| Expired lease recovery | test_expired_lease_requeues_and_stale_worker_cannot_finish |
| Output path traversal | test_missing_run_and_traversal on all four run routes |
| Per-client rate limits | test_rate_limit, test_rate_limit_window_and_per_client |
| OpenAPI/document agreement | tests/test_contract.py checks exact route/method set and full stable-code enum |
| Ruff, pytest, API CI | local checks above; CI to be verified before merging |

## Blockers and open questions

- No implementation blocker. The real adapter and engine health/version discovery
  remain T-006; main has no CPU engine or synthetic generator yet.
- Separate approved CI repair merged as #17, closing #16.

## Proposals outside scope

- Reconcile the engine exit-3 wording with the HTTP stable-code list through an ADR.

## Next three actions

1. [codex] T-003: after T-002 CI is green and merged, move its brief to done,
   reread SPRINT-QUEUE.md, and build the mocked map/i18n skeleton.
2. [codex] T-007: after T-003 merges, implement the fixture-backed burn-probability
   overlay. T-006 is gated until T-001, T-002 and T-004 have merged.
3. [codex] T-006: recheck the gate, integrate real CLI only when open, and tell the
   maintainer immediately when the overlay works against the real CPU engine;
   otherwise report the gate and wait after T-007.

## Notes for the next session

- The previous contract-question checkpoint is superseded by the maintainer's
  delegation and the ruling above. No further permission is needed for that mapping.
- Real engine command reserved for T-006: wildfire-sim run --config CONFIG
  --request REQUEST --landscape LANDSCAPE --out EMPTY_DIRECTORY.
- FakeEngine tests cover exits 0, 2, 3, 4, 5, unknown exits and timeout; tests
  generate a tiny georeferenced 4x4 UTM landscape and float32 TIFF output.
- Do not merge this task until the API CI job is green.
