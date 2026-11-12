# Checkpoint: 2026-11-12, claude, state review and sprint plan

- **Agent:** claude (planning at the maintainer's request)
- **Session length:** one session
- **Sprint:** 0 ends today; Sprint 1 starts on 13 November
- **Branch(es):** `docs/planning-2026-11-12-gpu-state-and-sprint`
- **PR(s):** #125 (this file), #126 (T-026), #127 (T-045) and the T-042 result pull request.
  None is merged by this session.

The maintainer said that the homelab is reachable over Tailscale and that the laptop's RTX 5050 is
plugged in, and asked for both GPU checks, a refined plan, a list of today's tasks, and a record of
every inconsistency found in the repository and in Linear.

Later in the same session the maintainer named the Linux user on the homelab, approved the
presentation fix, and asked Claude Code to act as the project's manager until 4 December: assign
the tasks, give more of them to Claude Code, and decide what is best without asking, except for
what only the maintainer can do. The section "Second part of the session" below records what
followed. Where it differs from the first part, the second part is the current state.

## The two GPU checks

| Machine | Reachable | Check | Result |
|---------|-----------|-------|--------|
| Laptop, RTX 5050 (`sm_120`) | Yes. `nvidia-smi`: RTX 5050 Laptop GPU, driver 621.14, 8151 MiB | Fresh CUDA build of `main` (`9876ff7`), then `ctest -L gpu` and the whole suite | **Passed.** All 17 `gpu` tests passed, the Kresna scenario included. Whole suite: 87 tests, 83 passed, 4 skipped, 0 failed |
| Homelab, GTX 1660 (`sm_75`) | Yes, once the maintainer named the Linux user: the laptop's key is accepted for that user. The first attempt, with the laptop's default login, was refused | `scripts/dev/gpu_check_sm75.sh` | **Passed**, after the CUDA toolkit was installed (it was missing). All `gpu` tests passed, CPU and CUDA agree with a maximum difference of 0. See "Second part of the session" |

Laptop details:

- Build: `cmake -S sim -B sim/build-cuda -G Ninja -DCMAKE_BUILD_TYPE=Release
  -DWILDFIRE_ENABLE_CUDA=ON -DCMAKE_CUDA_ARCHITECTURES=120`, inside `vcvars64.bat`, CUDA toolkit
  13.5. This is the CI job's command.
- The first run failed before any GPU test: the Python that CMake found (3.14, system-wide) has no
  numpy, so the fixture `gpu_generate_synthetic_01` failed and its 13 dependants were "Not Run".
  This was the session's environment, not the engine. The second run added
  `-DPython3_EXECUTABLE=<a venv with numpy>` and passed.
- The Kresna rasters are git-ignored. They were copied from an older worktree and their SHA-256
  values match `data/landscapes/kresna/manifest.json`, so `Cuda.ScenarioKresnaTile` really ran
  (27.6 s) and was not skipped.
- The four skipped tests are the Python data-script tests (`perimeter_rasterization`,
  `burned_area_comparison`, `plausibility_check`, `kresna_perimeter_dnbr`). The venv had numpy
  only. They are not GPU tests.
- No benchmark was run and no number in `docs/model/benchmarks.md` changed.

The laptop CI runner `wildfirebg-rtx5050` is **offline**. It is a console process started by
`start-wildfire-runner.cmd`. Its log shows the last GPU job on `main` on 10 November (22:06 UTC,
succeeded) and then an exit. The installed guard has the same SHA-256 as
`scripts/ci/gpu_runner_guard.ps1`. This session was not allowed to start the runner.

## Done this session

- Read the state from `origin/main`, the open pull requests and Linear, in a fresh worktree.
- Ran the laptop GPU check (above). Tried the homelab and stopped at the login.
- `docs/plan.md`: state on 12 November, the execution diagram without the finished work, the
  milestone table with a state column, the machines table, three risk rows, and the maintainer's
  open items in today's order.
- Briefs: moved T-049 and T-050 to `done/`. Wrote the missing briefs for T-015, T-026 and T-042
  from their Linear issues. Updated T-022 (what is left), T-024 (laptop state) and T-047 (homelab
  state, CUDA toolkit not verified).
- `agents/shared/linear-workflow.md`: the "waiting for" table now says that the redesign is merged,
  that the laptop GPU needs the runner online for an engine merge, and that a reachable homelab is
  not a checked homelab.
- Both session prompts: the sprint goal no longer names finished work.
- `agents/shared/conventions.md`: the last task ids are T-056 and M-21.

## Tasks for today, 12 November

**Maintainer**

1. [WIL-80 M-19] The homelab check. On the homelab run `bash scripts/dev/gpu_check_sm75.sh
   --check-only` first: it says in a few seconds whether the driver, `nvcc` and the compiler are
   there. Then the full run, and paste `gpu-check-sm75-result.md`. Or add the laptop's public key
   (`~/.ssh/id_ed25519.pub`) to your user on the homelab and name the user, and an agent runs it.
2. Start the laptop runner: run `C:\Users\Gigabyte\actions-runner-wildfire\start-wildfire-runner.cmd`
   in its own terminal and leave it open.
3. Start a Codex session on [WIL-83 T-045]. It is due today and has no pull request.
4. [WIL-93 M-20] The VM, the domain and the tailnet. Due tomorrow.
5. [WIL-22 M-07] the demo review and [WIL-24 M-02] branch protection. Both are overdue or due today.
6. Merge this pull request. Merge or close #121.

**Codex**

1. [WIL-83 T-045] Store run outputs in PostgreSQL.
2. [WIL-84 T-046] Queue rules for remote workers, as soon as T-045 is merged.
3. [WIL-90 T-052] Arrival-time API, any time after T-045.

**Claude**

1. [WIL-52 T-026] Bring the three presentation files up to the report: the comparison with the
   2017 fire is no longer "the next step" (see the list below, item 8).
2. [WIL-75 T-042] Record the GTX 1660 row as soon as the result file exists.
3. [WIL-66 T-034] The first optional web issue. It is not blocked: T-041 is Done.

## What is left for the project

- **Deployment path (Codex, then the maintainer's machines):** T-045, T-046, T-014, T-023, T-024,
  T-047. Nothing here has started. The site must be live on 17 November by the plan.
- **Animation:** T-052 (Codex), then T-053 (Claude). Gates on 20 and 27 November; the first two
  gates are already met.
- **GPU machines:** M-19 and T-042 for the GTX 1660; T-056 for the runner at logon.
- **Deliverables:** the maintainer's read-through (T-022, T-026), the slides (M-12), the video
  (M-11), the approval of the Bulgarian texts (M-10), the fact pass (T-015) and the final docs
  pass (T-016).
- **Decisions and process:** M-01, M-02, M-06, M-07, M-17 and M-18, M-21, then the freeze review
  (M-15) on 1 December and the submission (M-14) on 4 December.

## Inconsistencies found

Fixed in this pull request:

1. `docs/plan.md` described 10 November: the laptop "unplugged", the homelab "powered off", the
   redesign as the maintainer's first action, and seven finished tasks still in the diagram.
2. The briefs of T-049 and T-050 were in `active/` with "In review", two days after their merge.
3. T-015, T-026 and T-042 were taken on 9 November without a brief
   (`agents/shared/linear-workflow.md`, "Picking the next task", step 5).
4. The T-022 brief listed report section 6 as open; it was merged in #118.
5. The T-024 and T-047 briefs gave the machine state of 10 November.
6. The "waiting for" table treated "runner online" as the only sign of the laptop GPU, and said
   nothing about a homelab that is on but unchecked. The redesign row read as still open.
7. Both session prompts named finished work as the sprint goal.

Found and not fixed here, with the owner:

8. **[claude, WIL-52 T-026] The presentation contradicts the report.** Report section 6 gives a
   Jaccard index of 0.00 at the 0.5 threshold. `docs/presentation/qa.md` question 24,
   `outline.md` slide 10 and `real-vs-simplified.md` ("Accuracy") still say the comparison is the
   next step. This is the one finding that touches a deliverable.
9. **[codex, WIL-95 T-056, new] The runner does not start with the laptop.** See above.
10. **[codex, WIL-51 T-016] `docs/runbook.md`, "Sections to complete",** cites ADR-0010 and
    ADR-0011 for the worker and Docker Compose. ADR-0018 supersedes ADR-0011 and amends ADR-0010.
    The runbook also does not say that a local run of the `gpu` tests needs
    `-DPython3_EXECUTABLE` when the first Python on PATH has no numpy (`sim/README.md` says numpy
    is needed, not how to point CMake at it).
11. **[maintainer, WIL-96 M-21, new] Linear dates.** M-19 has 10 November on the issue and
    20 November in the Schedule document; M-01 has 12 November and 20 November. M-07, M-17 and M-02
    are overdue. T-042 is overdue only because it waits for M-19.
12. **[maintainer, M-21] Linear milestone names** still describe the first plan, not the sprints
    as re-cut on 10 November.
13. **[maintainer, M-21] Four Linear onboarding issues** are in Todo outside the project.
14. **[codex] The title of WIL-94 (T-055)** says nine open Dependabot pull requests. Five were
    closed on 10 November; #85, #87, #89 and #91 are open and held until T-045 and T-046.
15. **[maintainer, M-21] #121** has been open since 10 November with green checks. Its branch is
    the only remote branch besides `main` and Dependabot's.
16. **[maintainer, M-21] Local checkouts:** 27 `WildfireBG*` folders and 24 worktrees. The oldest
    checkout is on an abandoned branch with uncommitted files.
17. **The comments on M-19 disagree** about who runs the check (9 November: the maintainer;
    10 November: either). Today's comment states the two ways again.

## Second part of the session

### The homelab check

- Login: `ssh velislav@homelab` works with the laptop's existing key. No password was used and
  nothing was changed in the homelab's SSH configuration.
- **The CUDA toolkit was missing.** `--check-only` printed `MISSING: nvcc not found` and
  `MISSING: numpy`. The driver was there: `nvidia-driver-595-open`, 595.99.02, GTX 1660, 6144 MiB.
- Installed without sudo, in the maintainer's home directory: the CUDA toolkit 12.9.1 from
  NVIDIA's runfile into `~/cuda-12.9` (toolkit only, about 6 GB; the downloaded installer was
  deleted afterwards), and numpy in `~/wf-venv`. Nothing outside the home directory changed. The
  toolkit is not on the default `PATH`: a shell that needs it runs
  `export PATH=$HOME/cuda-12.9/bin:$PATH` and `source ~/wf-venv/bin/activate` first.
- The check then passed at `9876ff7`: all 17 `gpu` tests, equivalence maximum difference 0 against
  the 0.01 tolerance, and the benchmark. The Kresna scenario was skipped in the first run because
  the tile was not on the homelab. The two rasters were then copied from the laptop (their SHA-256
  values match the manifest there too) and the check was run again with the tile.
- The numbers are recorded from the result file in `docs/model/benchmarks.md` by the T-042 pull
  request, not here.
- Left on the homelab: `~/cuda-12.9`, `~/wf-venv`, `~/cuda-install` (logs and two small scripts)
  and the updated clone `~/WildfireBG` with its build in `sim/build-sm75`.

### Manager decisions (delegated by the maintainer on 12 November)

1. **Claude Code takes the API half of the critical path:** T-045, T-046 and T-052, as a lane
   takeover. Reason: the maintainer has more usage on Claude Code, and T-045 had not started on its
   due date. Codex reviews each of these pull requests, because it owns `api/`.
2. **Codex starts T-014 now, in parallel,** instead of after T-046. `deploy/` and `api/` share no
   file. T-014 is merged only after T-046, and is tested against it first.
3. **T-023's script is unblocked** for Codex, against the local stack.
4. **New: T-056** (start the laptop runner at logon, Codex) and **M-21** (housekeeping answers that
   only the maintainer can give).
5. **The homelab toolkit was installed in user space** rather than waiting for a sudo install.
6. **Not decided here: who merges.** The repository rule still says that an agent merges only
   when the maintainer says so in the session. This session did not merge anything. The maintainer
   is asked whether agents may merge on green checks and a review from the other lane until
   4 December; without that, every merge waits for him.
   **Answered the same day:** yes. Agents may merge on green checks and a review from the other
   agent until 4 December, and documentation-only pull requests on green checks alone. The rule is
   in `agents/README.md` ("Merging until 4 December"). He also started the laptop runner; it was
   online when this was written.

These are written into `agents/README.md` ("Assignment from 12 November"), `docs/plan.md`, the
briefs, both session prompts, `AGENTS.md` and `CLAUDE.md`.

### Work done after the planning

- **T-026 (#126):** the outline, the question list and the real-versus-simplified sheet now state
  the comparison result as report section 6 does. Inconsistency 8 below is fixed by it.
- **T-045 (#127):** run outputs stored in PostgreSQL. 166 API tests pass; a real run through the
  local stack on the RTX 5050 was stored and served. Details in
  `checkpoints/2026-11-12-claude-T-045-run-outputs.md` on that branch.
- **T-042:** the GTX 1660 row, in its own pull request.

### More inconsistencies, found while doing that work

18. **[claude, fixed with T-042] The English report and its appendix** said that the GPU tests do
    not yet run in CI and listed that as future work. They have run on the laptop runner since
    9 November.
19. **[claude, T-015] Report section 9** still lists "validation against the Kresna 2017 fire" as
    future work in the words used before the comparison was run. Section 6 has the result. The
    fair test (surveyed ignition, wind record) is the future work.

## Linear changes made

- **Created:** T-056 (WIL-95, Codex, Backlog) and M-21 (WIL-96, Maintainer, Backlog).
- **Comments, state unchanged:** M-19 (WIL-80), T-042 (WIL-75), T-047 (WIL-85), T-024 (WIL-49),
  T-026 (WIL-52), T-045 (WIL-83), T-016 (WIL-51).
- **Schedule document:** "where the project stands" and the sprint lists brought to 12 November.
- **Project status update:** posted, health "at risk" (the deployment path has not started).
- No due date, milestone, priority or state of an existing issue was changed in the first part.
- **Second part:** T-045 (WIL-83), T-046 (WIL-84) and T-052 (WIL-90) carry the label `Claude`
  instead of `Codex`, each with a "lane takeover" comment. T-045 is In Review with #127. T-014
  (WIL-39) is no longer blocked by T-045 and T-046; its description says to start now and merge
  after T-046. Comments on T-026 (WIL-52), M-19 (WIL-80), T-042 (WIL-75) and T-047 (WIL-85).

## Decisions made or changed

None.

## Contracts touched

- `docs/engine-interface.md`: none
- `docs/api.md`: none
- `config/spread_model.yaml`: none

## Tests and checks

- RTX 5050, `main` at `9876ff7`: `ctest -L gpu` 17 of 17 passed; whole suite 83 passed, 4 skipped,
  0 failed, 113.9 s.
- `bash scripts/check_commits.sh origin/main HEAD` and `bash scripts/check_spdx.sh`: see the pull
  request.
- No source file changed, so no API or web test was run.

## Blockers and open questions

- Resolved in the second part: the homelab check ran and passed.
- The runner is offline. Do not merge a change to `sim/`, `config/` or `scripts/data/` before it
  is started.
- Resolved in the second part: T-045 is written and waits for Codex's review (#127).
- Open: who merges. See "Manager decisions", point 6.

## Proposals outside scope

- Item 10 above, for the runbook's owner.
- A Linear due date for M-19 that matches its use: the check is wanted now, because an install or
  a defect on `sm_75` needs time before T-047 (24 November).

## Next three actions

1. [codex] [WIL-83 T-045] Review #127. Then [WIL-39 T-014]: write the deployment files now.
2. [claude] [WIL-84 T-046] Queue rules for remote workers, on top of T-045. Then [WIL-90 T-052].
3. [maintainer] [WIL-93 M-20] The VM, the domain and the tailnet, due 13 November. Start the laptop
   runner. Answer the merge question above.

## Notes for the next session

- To run the `gpu` tests locally on the laptop: build as above with
  `-DPython3_EXECUTABLE=<python with numpy>`, and copy `fuel.tif` and `elevation.tif` into
  `data/landscapes/kresna/` (check them against the manifest) if the Kresna scenario should run.
- The worktree `Projects\WildfireBG-sprint-1112` holds this branch and a CUDA build in
  `sim/build-cuda`. Remove it after the merge.
