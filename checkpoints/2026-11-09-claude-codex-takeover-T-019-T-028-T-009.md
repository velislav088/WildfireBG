# Checkpoint: 2026-11-09, claude, Codex takeover (T-019, T-028, T-009)

- **Agent:** claude, working in Codex areas (`api/`, `web/`, `scripts/dev/`, `.github/`) under the
  maintainer's one-time authorisation for WIL-29, WIL-33 and WIL-27 (Codex out of usage)
- **Session length:** one session, after the prototype close-out of the same day
- **Sprint:** 1
- **Branch(es):** `feat/T-019-engine-device-policy`, Dependabot branches, `ci/T-028-dependabot-monthly`,
  `feat/T-009-playwright-e2e`, `docs/T-019-T-028-T-009-session-checkpoint`
- **PR(s):** #44 (WIL-29); #7, #6, #8, #9 and #45 (WIL-33); #56 (WIL-27); this one

## Done this session

- **WIL-29 (T-019), #44.** Codex's unpushed branch `feat/T-019-engine-device` (2722e58, 69dc151) was
  reviewed and rebased onto main. Its ADR was renumbered to ADR-0015, because ADR-0014 is the
  landscape origin. `WILDFIRE_ENGINE_DEVICE` (`cpu` default, `cuda`, `auto`) is passed as `--device`.
  `auto` falls back to the CPU, with the warning `engine_cpu_fallback`, only on the engine's two
  "no CUDA" exit-5 messages. `cuda` is strict. Optional `device` on run metadata and `engine_device`
  on health. Docs: `.env.example`, runbook (Windows CUDA build with Ninja + vcvars64),
  `docs/demo/README.md` device table.
- **WIL-33 (T-028).** All four action bumps were reviewed against their release notes (no breaking
  change for our use), rebased onto main, and merged on green checks: #7 setup-python 5→7, #6
  action-gh-release 2→3, #8 checkout 4→7, #9 setup-node 4→7. #45 sets Dependabot to monthly.
- **WIL-27 (T-009), #56.** Playwright 1.64.1 flows in `web/e2e/`: success with overlay and legend,
  the translated `ignition_outside_landscape` error, and the 360 px layout. They run against an
  HTTP-level mock of `docs/api.md`, because the in-app MockApi cannot return errors. New CI job
  "Web end-to-end (Playwright)" uploads screenshots and traces on failure. Brief written from Linear
  first. `web/README.md` covers local and manual smoke runs.
- Briefs T-009, T-017 and T-019 moved to `agents/tasks/done/`.

## Decisions made or changed

- ADR-0015 (Codex's ADR, renumbered): engine device policy and the two optional API fields.
  Health `engine_device` reports the **configured policy**, not a GPU probe. Codex recorded that the
  maintainer confirmed this; the PR asked the maintainer to say if they want otherwise.

## Contracts touched

- `docs/engine-interface.md`: none
- `docs/api.md`: optional `device` (GET /v1/runs/{id}) and `engine_device` (GET /v1/health), as
  pre-approved in WIL-29 and the session brief
- `config/spread_model.yaml`: none

## Tests and checks

- Main CI green after every merge: 42549988411 (#44), 42551390026 (#7), 42551514095 (#6),
  42551774326 (#8), 42552099023 (#45, includes #9), 42553128827 (#56, with the new e2e job).
- API: 102 passed, 3 skipped (Windows); ruff clean. Web: lint, typecheck, Vitest 29 passed, build.
- WIL-29 on the RTX 5050 (driver 621.14, CUDA 13.5, engine 0.2.0 from the branch), Kresna, 500
  members, 6 m/s:

| Policy | Build | Run | Device | Engine time |
|---|---|---|---|---|
| cuda | CUDA | run_708665c55e814f6588a2738172db04e5 | cuda:NVIDIA GeForce RTX 5050 Laptop GPU | 1.26 s |
| auto | CUDA | run_82d5f49921b04c93bbdf6dea449903fb | cuda:NVIDIA GeForce RTX 5050 Laptop GPU | 1.21 s |
| auto | CPU only | run_decd9bb641af4a6283a8a9d32454f038 | cpu (fallback warning logged) | 7.37 s |
| cpu | CUDA | run_5e54c32cf10c4e439671d9b7ac74a5d7 | cpu | 6.95 s |
| cuda | CPU only | run_7fbe43d8ad494d93861ebb409c59d3fa | failed, engine_error, no fallback | n/a |

- WIL-27: 3 passed locally in 11 s. `--repeat-each=10` gave 30/30 twice (default workers and 8
  workers), with no retries. A mutation check failed all three tests with a screenshot and trace for
  each. In CI the test step takes 11 s and the job 80 s.

## Blockers and open questions

- Merging #45 triggered an immediate Dependabot scan, which opened ten pip/npm PRs, #46 to #55
  (several majors: vite 8, react-i18next 17, @vitejs/plugin-react 6, jest-dom 7). They are left
  open; WIL-33 excludes Python and npm versions.
- Dependabot reports that the labels in `.github/dependabot.yml` (`type:chore`, `module:ci`,
  `module:api`, `module:web`) do not exist in the repository.
- Self-hosted runners (WIL-30) need runner v2.327.1 or later for the Node 24 actions now in use.
- Codex's superseded local branch `feat/T-019-engine-device` and its untracked files
  (`api/T-019-PLAN.md`, a checkpoint, the moved T-017 brief) remain in
  `C:/Users/Gigabyte/Projects/WildfireBG`, untouched. They can be deleted.

## Proposals outside scope

- New Backlog issue (Codex, ci, Low): "Triage the pip and npm Dependabot PRs and fix the Dependabot
  labels". It would cover #46 to #55 (merge or close each with a reason, with ignore rules for
  deferred majors) and either creating the four labels or removing them from the config.
  **Not created:** the Linear create call was refused by this session's permission check.

## Linear updates for the maintainer

Done in Linear:

- WIL-29: takeover comment; In Progress → In Review (#44) → Done, with comments.
- WIL-33: In Progress → In Review (#45) → Done, with the per-PR review in comments.
- WIL-27: In Progress → In Review (#56) → Done, with comments.

**Not done (permission refused), please do by hand:**

- Create the Backlog issue described under "Proposals outside scope".

## Next three actions

1. [maintainer] Create the Dependabot triage issue above. Then [codex] triage #46 to #55 and fix
   the labels.
2. [codex] WIL-37 T-012: Bulgarian locale and missing-key CI check. Unblocked now that WIL-27 is
   Done; the Playwright flows read text from the locale file and can run per locale.
3. [maintainer] WIL-25 M-05: decide `bounds`, which unblocks [codex] WIL-34 T-018. That covers
   exact overlay placement on UTM tiles and the rectangle on the map.

## Notes for the next session

- CUDA engine on Windows: `vcvars64.bat`, then `cmake -G Ninja ... -DWILDFIRE_ENABLE_CUDA=ON`. The
  Visual Studio 18 generator cannot enable CUDA. The worktree
  `C:/Users/Gigabyte/Projects/WildfireBG-ci63` has both builds, `sim/build` (CPU) and
  `sim/build-cuda`, plus the Kresna tile. Its `.env` is back to ports only; all stacks are stopped.
- To get a fresh Dependabot rebase, comment `@dependabot rebase`. It ignored the comment on #6, so
  `gh pr update-branch --rebase` was used there.
- Playwright: `cd web && npm run test:e2e`. The browser revision for 1.64.1 is installed on the
  laptop.
