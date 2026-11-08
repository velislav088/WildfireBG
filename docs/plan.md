# Project plan: WildfireBG

Single source of truth for scope, schedule and decisions. Decisions are in `docs/decisions/`.
Progress is in `checkpoints/`. Tasks are in `agents/tasks/` and on the GitHub Project.

## Pitch

A browser tool where you click a point on a map of Bulgaria, set the wind, and see where
a fire is likely to spread, computed by thousands of randomized simulations on a GPU.

## Tournament

- **Event:** Bulgarian national informatics competition, distributed applications
  category, grade 12.
- **Deadline:** 4 December 2026. Working prototype required; the project must be public and
  reachable before and during the event.
- **Presentation:** 10–15 minutes, then questions on what it solves, how it solves it and
  where it is used.
- **Documentation:** about 5 pages (confirm with the current reglament).
- **Test accounts:** the reglament requires examples only when accounts exist. WildfireBG
  has none, so none are required. Confirm this against the reglament text in writing.

## Scope

**In scope for the tournament**

- CPU reference engine and CUDA engine (matching within tolerance).
- Job API and job queue.
- Web map with click-to-ignite, wind controls, probability overlay, English and Bulgarian UI.
- One synthetic landscape, then one real Bulgarian tile.
- Validation against Kresna Gorge 2017, if time allows. Otherwise stated as future work.
- Documentation, presentation, demo video.

**Out of scope (named as future work)**

- Operational forecasting, live weather, historical wind, spotting, crown fire, Rothermel
  and FARSITE integration, per-cell moisture, accounts, multi-region support.

## Schedule (4 weeks at 6–10 h per day)

| Sprint | Dates | Goal | Exit criterion |
|--------|-------|------|----------------|
| 0 | 8–12 Nov | Foundation and CPU engine | Repo, CI, contracts and CPU engine produce a raster from a request |
| 1 | 13–22 Nov | API, web app, CUDA engine | Browser run end-to-end on CPU; CUDA matches CPU within tolerance |
| 2 | 23 Nov – 1 Dec | Real landscape, validation, polish | Bulgarian tile live; validation done or cut; feature freeze on 1 Dec |
| 3 | 2–4 Dec | Freeze and rehearsal | Docs final, demo video recorded, presentation rehearsed |

Feature freeze on **1 December**. Anything not done is named as future work, not
rushed in on 3 December.

## Risk register

| Risk | Likelihood | Impact | Response |
|------|-----------|--------|----------|
| Validation data for Kresna not obtained | Medium | High | Present model as unvalidated and state the plan; validation is not a MVP gate |
| CUDA results diverge from CPU | Medium | Medium | Equivalence tests and documented tolerance; CPU remains the reference |
| Laptop unavailable or unstable on judging day | Medium | High | Backup video; rented GPU for the window (ADR-0010) |
| Scope creep | High | High | Feature freeze 1 Dec; scope boundary above |
| Agent output drifts from contracts | Medium | Medium | Contract tests; CODEOWNERS on contracts; reviews |
| Land cover mapping to fuel classes is wrong | High | Medium | Documented as an assumption; sensitivity note in the report |

## Decisions

All decisions are recorded as ADRs. The index is `docs/decisions/README.md`.

## Open items for the maintainer

- Repo owner and name: `velislav088/WildfireBG`.
- Project board: "WildfireBG Project" on the personal account.
- Confirm the reglament wording on documentation length and test accounts.
- Approve ADR-0011 (deployment) and choose the VM provider.
