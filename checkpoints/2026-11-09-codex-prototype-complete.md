# Checkpoint: 2026-11-09, codex, prototype complete

- **Agent:** codex
- **Session length:** prototype implementation through final task closure
- **Sprint:** 1
- **Branch(es):** `docs/T-006-close-prototype`; implementation branches in linked PRs
- **PR(s):** #17 CI repair; #19 T-002; #21 T-003; #28 T-007; #30 T-006

## Done this session

- All requested prototype tasks merged with green CI. The real CPU browser flow
  works: select ignition, set wind, submit, poll and view burn probability.
- After #30 merged and #13 closed, moved the T-006 brief to done and marked every
  criterion checked against its evidence table and green CI. T-002, T-003 and
  T-007 briefs were already moved after their respective merges.
- Reread SPRINT-QUEUE.md. Next Codex item T-009 has its gate met but says brief
  pending; no T-009 file exists in agents/tasks/active/. Stop as instructed.

## Decisions made or changed

- None in this closure. During implementation, maintainer confirmed the NW grid
  origin. API environment additions stayed in api/.env.example under the scope rule.

## Contracts touched

- `docs/engine-interface.md`: none by this work.
- `docs/api.md`: none by this work; approved upstream clarifications consumed.
- `config/spread_model.yaml`: none by this work; upstream 0.2-provisional used.

## Tests and checks

- #30 CI: API, web, engine and repository checks all succeeded; GPU job skipped by
  existing event policy. Same relevant checks green before each prior task merge.
- API: ruff clean; 47 unit/integration-with-fake-or-stub tests pass, one opt-in
  real-engine test skips without environment configuration.
- Real CPU opt-in: 1 passed against engine 0.2.0 at b3ac3f5 and PostgreSQL 16.6.
- Web: lint/typecheck/build clean; 24 tests pass.
- Actual engine 0.2.0 browser run_f024d33b6173448d8d795e7c661691de succeeded with
  device cpu, 500 members, wind 6 m/s toward 225 degrees, max_steps 400, 23 ms.
  Valid 64x64 float32 TIFF (16,670 bytes) displayed on the map, no page errors.
- Keyboard opacity, retention across runs, educational notice and 360px no-scroll
  layout checked in the actual browser. Screenshots inspected.
- Acceptance criterion to named test/check mappings:
  - T-002: checkpoints/2026-11-08-codex-T-002-job-api.md.
  - T-003: checkpoints/2026-11-08-codex-T-003-web-map.md.
  - T-007: checkpoints/2026-11-09-codex-T-007-probability-overlay.md.
  - T-006: checkpoints/2026-11-09-codex-T-006-real-cpu-prototype.md.
- One upstream Starlette TestClient deprecation warning remains; no test failure.
- Closure changes are task records/checkpoint only; git diff --check passes.

## Blockers and open questions

- T-009 approved brief is missing. Do not start it from the title alone.

## Proposals outside scope

- Add landscape bounds through a future approved contract change. No client extent
  workaround was implemented. The small synthetic tile remains deliberately artificial.

## Next three actions

1. [maintainer] T-009: provide the approved Playwright click-to-overlay task brief.
2. [codex] T-009: reread the latest checkpoint/queue and that brief when supplied;
   branch from latest main and implement only its approved scope.
3. [codex] T-012: after T-009 merges, check its gate and approved brief in the queue
   before beginning Bulgarian locale work.

## Notes for the next session

- Prototype left running: http://127.0.0.1:5173; API http://127.0.0.1:8000.
- Use synthetic tile near 41.96810 N / 24.59810 E and zoom in before clicking.
  This is artificial data at an arbitrary geographical location.
- API development helper PID 33784 uses isolated PostgreSQL on 127.0.0.1:52307
  under api/.venv/prototype-postgres. Worker/API production code is used by the helper.
- Web server is in C:/Users/Gigabyte/Projects/WildfireBG-web, with ignored .env.local
  selecting the real API. Runtime files and screenshots stay under ignored API .venv.
- Normal reproducible API/worker commands and environment settings: api/README.md
  and api/.env.example. No runtime outputs or executables were committed.
- Claude Code continues its separate T-005/T-008 lane; do not modify its worktree.
