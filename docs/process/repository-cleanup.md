# Repository cleanup record

Date: 9 November 2026. Task: WIL-76 / T-043. No source, contract, visibility, protection or history rewrite was made. Remote refs were removed through REST; normal worktree removal was used without force.

## Safety proof

A branch was eligible only when its exact head SHA matched a merged PR and that PR's merge commit was reachable from current main. This accounts for squash merges: Git's ancestry-only branch check does not identify their original heads as merged. Heads with any additional/unmatched work were retained. Heads and clean worktree status were checked again immediately before deletion. No force-push occurred.

## Removed remote branches

24 merged remote heads removed.

| Branch | Merged PR |
| --- | ---: |
| `docs/T-000-adr-0012-raster-io` | #12 |
| `docs/T-000-claude-next-briefs` | #25 |
| `docs/T-000-contract-clarifications` | #26 |
| `docs/T-000-full-sprint-queue` | #11 |
| `docs/T-000-prototype-briefs` | #15 |
| `docs/T-000-sprint-0-prompts` | #10 |
| `docs/T-006-close-prototype` | #31 |
| `docs/T-022-figure-architecture` | #38 |
| `docs/T-022-report-draft` | #36 |
| `docs/linear-workflow` | #32 |
| `feat/T-001-cpu-reference-engine` | #18 |
| `feat/T-002-job-api-skeleton` | #19 |
| `feat/T-003-web-map-skeleton` | #21 |
| `feat/T-004-synthetic-landscape` | #20 |
| `feat/T-005-counter-rng` | #29 |
| `feat/T-005-cuda-engine` | #33 |
| `feat/T-006-real-engine-adapter` | #30 |
| `feat/T-007-burn-probability-overlay` | #28 |
| `feat/T-008-bulgaria-landscape-pipeline` | #34 |
| `feat/T-010-cuda-equivalence-benchmark` | #35 |
| `feat/T-017-local-stack` | #37 |
| `fix/T-000-api-contract-note` | #27 |
| `fix/T-001-config-demo-fire-parameters` | #22 |
| `fix/T-002-ci-module-gates` | #17 |

## Removed local branches

27 exact merged-PR local heads removed after attached worktrees were removed or absent. Local main was fast-forwarded with a non-force fetch, without touching the original dirty checkout.

| Branch | Merged PR |
| --- | ---: |
| `chore/T-033-dependabot-triage` | #62 |
| `ci/T-028-dependabot-monthly` | #45 |
| `docs/M-07-demo-evidence` | #42 |
| `docs/M-07-session-checkpoint` | #43 |
| `docs/T-000-web-ownership` | #75 |
| `docs/T-006-close-prototype` | #31 |
| `docs/T-022-report-draft` | #36 |
| `docs/T-022-report-review` | #58 |
| `docs/T-044-private-readiness` | #77 |
| `feat/T-001-cpu-reference-engine` | #18 |
| `feat/T-002-job-api-skeleton` | #19 |
| `feat/T-003-web-map-skeleton` | #21 |
| `feat/T-004-synthetic-landscape` | #20 |
| `feat/T-005-counter-rng` | #29 |
| `feat/T-005-cuda-engine` | #33 |
| `feat/T-006-real-engine-adapter` | #30 |
| `feat/T-008-bulgaria-landscape-pipeline` | #34 |
| `feat/T-009-playwright-e2e` | #56 |
| `feat/T-010-cuda-equivalence-benchmark` | #35 |
| `feat/T-012-bulgarian-locale` | #59 |
| `feat/T-013-serve-kresna-tile` | #41 |
| `feat/T-017-local-stack` | #37 |
| `feat/T-019-engine-device-policy` | #44 |
| `feat/T-020-service-limits` | #64 |
| `feat/T-021-accessibility` | #63 |
| `feat/WIL-64-footer-attribution` | #40 |
| `fix/T-002-ci-module-gates` | #17 |

## Removed clean worktrees

Only verified project-sibling paths were removed. Generated ignored dependency caches in these completed worktrees were disposable; private configuration/data worktrees were explicitly excluded.

| Worktree sibling | Merged PR |
| --- | ---: |
| `WildfireBG-ci` | #17 |
| `WildfireBG-t012` | #59 |
| `WildfireBG-t020` | #64 |
| `WildfireBG-t021` | #63 |
| `WildfireBG-t033` | #62 |
| `WildfireBG-t044` | #77 |

## Labels and GitHub issues

Removed labels with zero usage across all existing issues and PRs, after checking again before deletion: `accessibility`, `bug`, `documentation`, `duplicate`, `enhancement`, `good first issue`, `help wanted`, `invalid`, `question`, `wontfix`.

Kept historical labels still attached to closed issues. Also kept `type:bug` and `sprint:2`: they have no current assignments but are referenced by the issue templates, so they are not unused configuration.

Remaining labels: `agent:claude`, `agent:codex`, `sprint:0`, `sprint:1`,
`sprint:2`, `status:ready`, `status:triage`, `type:adr`, `type:bug`, `type:task`.

There were no open GitHub issues to close. Added Linear migration comments to already-closed task issues #1, #2, #3, #4, #13, #14, #23 and #24. The already-closed #5 architecture decision and #16 CI repair remain historical records; no invented Linear replacement was assigned. No issue was reopened.

The Dependabot config still references labels that do not exist; this pre-existing finding is recorded in WIL-73 rather than triggering another configuration scan or inventing a new label taxonomy during cleanup.

## Files, ignore rules and size audit

- Archived completed T-020 and T-044 briefs from active/ to done/ after their merged main runs passed. The Claude-owned T-022 report brief remains active.

- Corrected the broken README link to the actual ADR-0005 filename and replaced its obsolete foundation-only status. No ADR was edited.

- Added the existing small web GeoTIFF fixture to the explicit .gitignore test exceptions, alongside the existing engine fixture exception.

- No tracked data/cache, runs, real .env, build, virtual environment or node_modules files were found. The three small GeoTIFF fixtures are intentional tests; the three tracked data JSON manifests are intentional metadata, not raster payloads.

- No tracked file exceeds 500,000 bytes (also none above 500 KiB). Largest is `docs/demo/screenshots/desktop-outside.png`, 369,584 bytes.

- All four demo PNGs remain referenced by demo README/run evidence. Both report figures remain referenced by the report. The Kresna screenshot and report Figure 2 share one Git blob; both paths are deliberately retained for standalone report packaging. Historical checkpoints are retained.

- No other tracked file or empty-directory placeholder was clearly dead; none was deleted speculatively. Git does not track ordinary empty directories.

## Deliberately retained local work

| Worktree sibling | Reason |
| --- | --- |
| `WildfireBG` | Uncommitted/untracked T-019 work; original main checkout. Never deleted. |
| `WildfireBG-ci63` | Contains private local configuration or cached/build data; retained. |
| `WildfireBG-ckpt` | Active cleanup/redesign or an open PR; retained. |
| `WildfireBG-claude` | Contains private local configuration or cached/build data; retained. |
| `WildfireBG-own` | Recently active engine-owner session; retained for handoff. |
| `WildfireBG-t015` | Active cleanup/redesign or an open PR; retained. |
| `WildfireBG-t022` | Active cleanup/redesign or an open PR; retained. |
| `WildfireBG-t029` | Active cleanup/redesign or an open PR; retained. |
| `WildfireBG-t041` | Active cleanup/redesign or an open PR; retained. |
| `WildfireBG-t043` | Active cleanup/redesign or an open PR; retained. |
| `WildfireBG-web` | Contains private local configuration or cached/build data; retained. |

In particular, `feat/T-019-engine-device` is not a merged PR head and contains
two superseded unpublished commits, `2722e58` and `69dc151`, plus untracked notes;
retained. Open branches `docs/T-015-model-doc-fixes`,
`docs/T-022-report-split`, `docs/T-022-session-checkpoint`,
`feat/T-029-sensitivity` and the active `feat/T-041-frontend-redesign` are retained.
Merged branches attached to retained data/session worktrees are also retained locally:
`docs/T-019-T-028-T-009-session-checkpoint`,
`docs/T-022-figure-architecture`, `feat/T-007-burn-probability-overlay`,
and `feat/T-042-gpu-check-sm75`. Local `main` and this cleanup branch remain.

The private/local-data siblings are `WildfireBG-ci63`, `WildfireBG-claude` and `WildfireBG-web`. The recent engine-session sibling is `WildfireBG-own`. Removing those remaining merged worktrees would discard local state or interrupt a current handoff, so this cleanup deliberately leaves them for the maintainer.

## Verification

- Fresh remote-head/open-PR comparison confirms only main and open PR branches remain; repeat immediately after opening this cleanup PR.

- Repository-relative Markdown file/image targets checked with a temporary Python checker outside the repo; the initial genuine README ADR typo was fixed. No repository link-check command existed. External/auth-only link behavior is covered by the private-readiness report; this file check does not claim an HTTP or heading-anchor audit.

- Ignore probes cover caches, landscape TIFFs, run outputs, real .env, virtual environments, node_modules and build objects.

- Normal repository CI must be fully green before merge; main must pass before the cleanup issue is marked Done. Canonical PR/run evidence is in Linear.
