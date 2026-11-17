# Checkpoint: 2026-11-13, claude, T-052 arrival-time raster in the API

- **Agent:** claude, in `api/` as a lane takeover; Codex reviews
- **Sprint:** 2 (pulled forward to 18 November)
- **Branch(es):** `feat/T-052-arrival-time-api`
- **PR(s):** the pull request that carries this file. **The `docs/api.md` change needs the
  maintainer's approval (ADR-0024).** Not merged.

## Done this session

- **ADR-0024** (Proposed): the API gains one additive, optional route and one optional result field.
- **The exact names for T-053 (web):**
  - route: `GET /v1/runs/{id}/arrival_time.tif`, media type `image/tiff`
  - field: `arrival_time_url` in `GET /v1/runs/{id}/result`, **absent (not null)** when the run has no file
  - file: float32, same grid as `burn_probability.tif`; mean ignition step over the members that burned;
    ignition cell `0`; no data `-1.0`; unit is simulation steps
  - answers: `409 run_not_ready` if the run has not succeeded; `404 run_not_found` if the run has no file
- **Worker:** `arrival_time_mean.tif` is a second, optional name beside the two required ones
  (`OPTIONAL_OUTPUT_NAMES`). A run from an engine without it still succeeds. The size cap applies.
- **API:** `Queue.has_output` (no content read), `Service.optional_file`, `RunResult.arrival_time_url`,
  `response_model_exclude_unset` on the result route (the pattern of `device`, ADR-0015).
- **Docs:** `docs/api.md` (result field and the new route, with the units and the no-data value repeated),
  `api/README.md`, the ADR index.
- No migration: `run_outputs` stores files by name.

## Decisions made or changed

- **ADR-0024 rather than a section of ADR-0021.** ADR-0021 is accepted and covers the engine; accepted
  ADRs are not rewritten.
- **A missing file is `404 run_not_found`,** as the brief says, whereas the two required files answer
  `503` when missing. A missing optional file is not a service fault.

## Contracts touched

- `docs/api.md`: **yes**, one optional route and one optional field, exactly as in ADR-0024.
- `docs/engine-interface.md`, `config/spread_model.yaml`: none.

## Tests and checks

- `ruff check .`, `ruff format --check .`: clean.
- `pytest -q`: 174 passed, 3 skipped (166 and 3 before). Eight new in `tests/test_arrival_time.py`: the
  stored and the offered file, the media type and the values, a run without the file (succeeds, field
  absent, `404`), a run not yet succeeded (`409`), a failed run (`409`), an unknown or malformed id
  (`404`), expiry removing the file, and the OpenAPI description (route present, field optional). The
  contract test passes with the new route documented.
- **Local stack, real engine:** a 500-member, 400-step run on `synthetic-01` succeeded on the RTX 5050;
  its result listed `arrival_time_url`; the route answered `200 image/tiff`, 1,048,874 bytes; an unknown
  run answered `404`. The stack was stopped afterwards.

## Blockers and open questions

- **For the maintainer:** approve the contract change on the pull request (ADR-0024).
- ADR numbers 0023 (T-060) and 0024 (this) are both open pull requests; renumber if another merges first.

## Proposals outside scope

- `web/src/api/mock.ts` and `web/e2e/mockApi.ts` need the route and the field; they belong to T-053.

## Next three actions

1. [claude, web] [WIL-92 T-053] Watch the fire grow, once the web pull requests are in.
2. [maintainer] Approve ADR-0023 (time scale) and ADR-0024 (this contract change).
3. [codex] Review #136 and this pull request.

## Notes for the next session

- The shared venv's editable install points at whichever worktree last ran `pip install -e api
  --no-deps --no-build-isolation`. It points at `WildfireBG-t052` now; repoint it before testing another
  worktree.
- The worktree has junctions for `api/.venv` and `web/node_modules` and an ignored `.env`.
