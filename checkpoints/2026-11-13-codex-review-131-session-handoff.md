# Checkpoint: 2026-11-13, codex, PR 131 review and session handoff

- **Agent:** codex
- **Session length:** final review after deployment/smoke implementation
- **Sprint:** 1
- **Branch:** `docs/T-057-review-findings`
- **PRs:** #127/#132 merged; #133/#135 draft and green; #131 reviewed, changes required.

## Done this session

- PR #127 reviewed, browser-verified and merged. Main CI passed at `68f8886`.
  WIL-83 Done, all acceptance checked; its brief moved to done in merged docs PR #132.
- T-014 implemented in draft #133. Latest head `72c8740` passed all CI, including three
  container builds, a real CPU run/downloads and proxy header/two-client-budget checks:
  https://github.com/velislav088/WildfireBG/actions/runs/43324586200 .
- T-023 implemented in draft #135. Head `2330408` passed normal CI and its dedicated
  five-test fake-server suite. Real local-stack smoke passed. PUBLIC_BASE_URL unset;
  public job skips on PRs. WIL-48 is In Review (PR open), with public acceptance unchecked.
  Normal CI: https://github.com/velislav088/WildfireBG/actions/runs/43324534073 .
  Smoke tests: https://github.com/velislav088/WildfireBG/actions/runs/43324534242 .
- Kept WIL-39 In Progress under its brief's explicit pending-deployment exception. Latest
  CI criterion checked in brief and Linear. No public site, account or domain was created.
- Created WIL-102 Backlog for removal of the tournament watch after 4 December, as required.
- PR #131 was the next Codex review while CI ran. Posted detailed findings on the PR and
  WIL-97; corrected its state to In Review. Source files unchanged; no merge.

## PR 131: findings that block merge

Reviewed head `d8789f2`. Three P2 regressions:

1. `web/src/styles.css:659-664`, phone overrides near 791/1237: `.map-notice` retains the
   desktop left offset. In a real 360px result viewport its box begins at x=420, hiding
   the educational disclaimer. Reset the mobile offset and test collapsed-sheet visibility.
2. `web/src/map/MapView.tsx:37-40` and 183-188: padded framing centers the landscape in
   the uncovered map area, but Enter/Space and crosshair use the full-map center. At
   780/900px, initial keyboard selection is outside the landscape; at 780 the crosshair
   is hidden behind the panel. Share the unobscured center and add tablet regressions.
3. `web/scripts/check-tokens.mjs:14-15,31-43`: checker copies accept `color: red`,
   `padding: 2vh`, `border-radius: 50%` and a raw colour assigned to a custom property.
   Close these bypasses and add checker regression tests to meet the explicit brief.

Existing 59 unit/36 Playwright tests, lint/typecheck/locales/tokens and CI pass; they miss
these cases. Fixes remain with Claude's active web lane. PR #134 (home page) was not reviewed
in this session and must account for its design-system prerequisite's fixes.

## PR 131: real-engine acceptance evidence

Built the exact PR web code into the isolated Caddy image against merged T-045 API,
PostgreSQL and CPU worker. Chromium submitted 500-member/400-step runs and rendered loaded
512x512 overlays without page errors:

- synthetic: `run_da856ea03e9b4183b54276feddcdeefc`
- Kresna: `run_b6e3f88d79b04a748c5af49890dd8765`
- phone disclaimer reproduction after synthetic: `run_5c494318075e4bb0afe0d8b1b00f5312`

This clears the missing real-run check in the PR body, not its three review findings.
Screenshots retained locally in the task's temp evidence directory; no infrastructure secret
or address is included in the source record.

## Cleanup and retained state

- Stopped/removed only the `wildfirebg-t014-review` test containers and network after tests.
  Its named database, landscapes and scratch volumes remain for evidence/reuse. The remote
  archive snapshot remains in `~/wildfirebg-t014-review`; it is not a release deployment.
- Confirmed the original ten unrelated containers are still running: mc-server, qbittorrent,
  grafana, prometheus, node-exporter, radarr, sonarr, prowlarr, jellyfin and portainer.
- Stopped this session's SSH forwarding helper. Removed the clean merged #132 docs worktree.
- Original main checkout has exactly the same uncommitted files as at session start.
  Existing agent worktrees/venvs remain. No force push or unrelated cleanup was performed.
- A local backup branch `feat/T-014-deployment-local-rebase` preserves an unpublished rebase;
  published #133 instead incorporated main with a normal merge to preserve shared history.

## Contracts and decisions

None changed. Accepted deployment design implemented; no API/engine algorithm changes.
Independent deployment/smoke review findings were fixed and verified before opening drafts.
Detailed evidence is in the preceding T-014/T-023 checkpoints. No deferred author-review
finding remains on those drafts; Claude's required lane reviews are still pending.

## Remaining acceptance and next three actions

1. [claude] [WIL-84 T-046] Implement queue rules; [WIL-97 T-057] fix the three review
   findings. Review deployment/smoke drafts before their eventual merge.
2. [codex] [WIL-39 T-014] After T-046, rebase and rerun Compose; exercise real release
   update/rollback, then complete domain/tunnel, reboot and operator acceptance with
   the maintainer. M-20/M-22 are unchanged maintainer work, not silently marked Done.
3. [codex] [WIL-48 T-023] After public setup, obtain phone-network, mail and scheduled-run
   evidence. Then T-024 laptop worker, T-047 homelab GPU and the remaining scheduled lane.
