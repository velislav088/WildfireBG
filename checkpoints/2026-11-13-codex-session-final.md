# Checkpoint: 2026-11-13, codex, final queue review and deployment state

- **Agent:** codex
- **Session length:** follow-up after T-046 arrived during the deployment session
- **Sprint:** 1
- **Branch:** `docs/T-057-review-findings`
- **PRs:** #127/#132 merged; #133/#135 draft and green; #131/#136 need fixes; #137 documents handoff.

## Current state (supersedes the preceding handoff's T-046 Todo entry)

- WIL-83 T-045 Done; checked brief is in `agents/tasks/done/` and #127/main CI are green.
- WIL-39 T-014 In Progress by its pending-deployment exception. Draft #133 head `72c8740`
  is fully green: images, real CPU stack, stored downloads and client/proxy tests pass.
- WIL-48 T-023 In Review. Draft #135 head `2330408` is fully green, including the five
  fake-server tests and malformed-response/slow-stream regressions. Public job skipped
  deliberately; public/tethered/mail/scheduled acceptance remains open.
- WIL-97 T-057 In Review. Three P2 design-system findings posted on #131; details and
  actual browser run IDs are in the preceding review checkpoint. No web source was edited.
- **WIL-84 T-046 is now In Review, PR #136**, not Todo. Reviewed exact head `9419f81` and
  posted three reproduced P2 landscape-claim findings. It is not merged or Done.

## T-046 review and deployment integration

Full API suite: 187 passed, 3 skipped; Ruff and PR CI green. Heartbeat/token/attempt tests
pass; no additional concurrency defect established. Changes required in `landscapes.py`:

1. Lines 107-108 return true for missing/null/list `checksums`, admitting unverified rasters.
   Require both pins and update fixtures; the real synthetic generator already writes pins.
2. Line 90 marks a landscape seen before checking raster existence. An unbuilt primary
   Kresna plus verified extra-root Kresna is listed by the API but never claimed. Match
   `all()`'s first-complete-copy fallback behavior.
3. Lines 101/111-114 allow malformed manifest shape and raster open/read failures to escape
   the per-tile check, terminating the worker. Validate shape, log and skip a bad tile.

These are in-scope fixes for Claude's active API task. Detailed reproductions and suggested
tests were posted on #136 and WIL-84. T-014 must wait for their resolution and final retest.

Before the verdict, overlaid that exact T-046 API into the isolated deployment snapshot,
built images and started the real stack. Both CPU runs and TIFF/manifest downloads passed:

- Kresna: `run_1e89277611014bac95c34b65b2f037a3`
- synthetic: `run_cffd1a0df6a44e8281768cbc59f58afd`

SQL records for each show `worker=host-cpu`, `attempts=1`, queued for **3.07 s** and succeeded.
This establishes the happy path and configured claim delay; it does not excuse the three
failing landscape cases. The final fixed/merged queue revision still needs this test.

## Documentation, cleanup and scope

READMEs, operational docs, task criteria, checkpoints and Linear reflect completed evidence
only. The required watch-removal Backlog item is WIL-102. No other task was marked Done.
Earlier cleanup was followed by this additional queue integration test; the isolated test
project is stopped again after the check. Its named evidence/data volumes and archive remain.
The ten original unrelated containers remain running. No sudo, account creation, domain,
public deployment, force push or original uncommitted-file modification was performed.
Review-only Vite port 4283 and this session's SSH forwarding helper are stopped.

No contract, model or ownership decision changed. The old validation venvs and active
Claude worktrees are retained. Source branches for deployment and smoke are clean and pushed.
The documentation handoff PR remains separate from implementation issue tracking.

## Next three actions

1. [claude] [WIL-84 T-046] Fix the three queue review findings; [WIL-97 T-057] fix its
   three design review findings. Review #133/#135 in the other lane.
2. [codex] [WIL-39 T-014] Review fixed queue code, merge only on green checks, incorporate
   it into deployment and retest. Finish tag rollback and staged-host acceptance. Public
   access still depends on the maintainer's M-20/M-22; reboot/operator checks stay open.
3. [codex] [WIL-48 T-023] Obtain actual public/manual/scheduled, phone-network and mail
   evidence after deployment; then continue T-024 and the ordered remaining worker tasks.
