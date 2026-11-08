# Sprint queue: 8 November to 4 December 2026

The order of work for each agent. Dates and goals come from `docs/plan.md`.

## How to use this

1. When you finish a task, merge its PR, move its brief to `agents/tasks/done/`, close its issue.
2. Take the next open item in **your** lane, in order. Check its gate first.
3. If the next item says **brief pending**, stop and tell the maintainer. Do not start it from memory.
4. Never start an item in the other agent's lane.
5. If a gate is not met, write it in your checkpoint. Then take the next item in your lane whose gate is met, and say so in the checkpoint. If none is open, wait.

The maintainer writes or approves each brief before its item starts.

## Sprint 0 (8–12 Nov): foundation and CPU engine

Exit: repo, CI, contracts and the CPU engine produce a raster from a request.

| Lane | Order | Item | Gate | Issue |
|------|------:|------|------|------:|
| Claude | 1 | ADR-0012 raster I/O decision | Maintainer accepts | #5 |
| Claude | 2 | T-001 CPU reference engine | ADR-0012 accepted | #1 |
| Claude | 3 | T-004 synthetic landscape generator | T-001 merged | #4 |
| Codex | 1 | T-002 job API skeleton with fake engine | none | #2 |
| Codex | 2 | T-003 web map skeleton with i18n | none (mocked API first) | #3 |

## Sprint 1 (13–22 Nov): API, web app, CUDA engine

Exit: browser run end-to-end on CPU; CUDA matches CPU within tolerance.

| Lane | Order | Item | Gate | Brief |
|------|------:|------|------|-------|
| Claude | 4 | T-005 CUDA kernels matching CPU within 0.01, sm_120 and sm_75 (includes ADR-0013) | T-001 and T-004 merged (met) | [brief](active/T-005-cuda-engine.md), #23 |
| Claude | 5 | T-008 Bulgaria landscape pipeline: Kresna tile from Copernicus DEM and land cover | T-004 merged (met) | [brief](active/T-008-bulgaria-landscape-pipeline.md), #24 |
| Codex | 3 | T-006 engine adapter calling the real `wildfire-sim` CLI | T-001, T-002 and T-004 merged | [brief](active/T-006-real-engine-adapter.md), #13 |
| Codex | 4 | T-007 burn-probability overlay on the map | T-003 merged (uses a fixture until T-006 lands) | [brief](active/T-007-burn-probability-overlay.md), #14 |
| Codex | 5 | T-009 Playwright test: one run from click to overlay | T-007 merged | pending |

## Sprint 2 (23 Nov – 1 Dec): real landscape, validation, polish

Exit: Bulgarian tile live; validation done or cut; feature freeze on 1 December.

| Lane | Order | Item | Gate | Brief |
|------|------:|------|------|-------|
| Claude | 6 | T-010 CUDA equivalence test and recorded benchmark (512×512, 500 members) | T-005 merged | pending |
| Claude | 7 | T-011 Kresna 2017 validation (Jaccard), or cut and document | T-008 merged | pending |
| Codex | 6 | T-012 Bulgarian locale and missing-key CI check | T-009 merged | pending |
| Codex | 7 | T-013 serve the Bulgarian landscape through the API | T-006 and T-008 merged | pending |
| Codex | 8 | T-014 deployment: Docker Compose and Caddy per ADR-0011 | ADR-0011 accepted | pending |

**Feature freeze: 1 December.** After this date no new item starts. Anything unfinished is named as future work.

## Sprint 3 (2–4 Dec): freeze and rehearsal

Exit: docs final, demo video recorded, presentation rehearsed.

| Lane | Order | Item | Gate | Brief |
|------|------:|------|------|-------|
| Claude | 8 | T-015 final pass on model and report facts (`docs/model`, `docs/report`) | 1 Dec freeze passed | pending |
| Codex | 9 | T-016 final pass on API, web and runbook docs | 1 Dec freeze passed | pending |
| Maintainer | — | Demo video, presentation rehearsal, final submission, repo public check | — | — |

## Lane summaries

- **Claude Code** finishes its engine work in Sprint 2, then validation and documentation.
- **Codex** finishes the API and the map in Sprint 1, then the Bulgarian UI and deployment in Sprint 2.
- **Maintainer** owns decisions (ADRs), the presentation, the video and the submission.
