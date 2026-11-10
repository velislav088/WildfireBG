# Project plan: WildfireBG

Single source of truth for scope, schedule and decisions. Decisions are in `docs/decisions/`.
Progress is in `checkpoints/`. Tasks and dates are in Linear (project "WildfireBG: tournament build"); briefs are in `agents/tasks/`.

Last revised: 10 November 2026 (planning session; see `checkpoints/2026-11-10-claude-planning.md`).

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
- **Documentation:** at most 5 A4 pages, in Bulgarian, plus a marketing brochure in Bulgarian.
  Confirmed by the maintainer on 10 November 2026 (ADR-0020).
- **Test accounts:** not required. WildfireBG has no accounts. If accounts are ever added, test
  accounts are added with them. Confirmed by the maintainer on 10 November 2026.
- **Still to confirm from the regulations text (M-01):** the file format and the submission
  channel, the brochure's format, the presentation equipment and internet, the date from which
  the site must be reachable, and any rule on licences or on tools used.

## Scope

**In scope for the tournament**

- CPU reference engine and CUDA engine (matching within tolerance).
- Job API and job queue, with workers on more than one machine (ADR-0018, ADR-0019).
- Web map with click-to-ignite, wind controls, a simulation length control, probability overlay,
  English and Bulgarian UI.
- One synthetic landscape and one real Bulgarian tile (Kresna Gorge).
- A public deployment on an EU VM with a CPU worker, and GPU workers on the maintainer's
  machines.
- Comparison with the Kresna Gorge fire of August 2017, reported honestly (T-011b).
- Spread over time: an arrival-time raster and an animation, **if** it meets its date gates
  (T-051 to T-053, decision M-16). Otherwise future work.
- Report and brochure in Bulgarian, presentation, demo video.

**Out of scope (named as future work)**

- Operational forecasting, live weather, historical wind, spotting, crown fire, Rothermel
  and FARSITE integration, per-cell moisture, accounts, multi-region support.

## Schedule

| Sprint | Dates | Goal | Exit criterion |
|--------|-------|------|----------------|
| 0 | 8–12 Nov | Foundation and CPU engine | Repo, CI, contracts and CPU engine produce a raster from a request |
| 1 | 13–22 Nov | Remote workers and public deployment | The site is live on a public HTTPS address; a run from it is computed on a GPU worker over the tailnet and on the CPU worker when no GPU is online |
| 2 | 23 Nov – 1 Dec | Backup GPU, deliverables, polish | Homelab worker proven; Bulgarian report and brochure drafted; animation merged or cut; feature freeze on 1 Dec |
| 3 | 2–4 Dec | Freeze and rehearsal | Docs final, demo video recorded, presentation rehearsed, project submitted |

Feature freeze on **1 December**. Anything not done is named as future work, not
rushed in on 3 December.

**Where the project stands on 10 November.** The original goals of Sprints 0 and 1, and most of
Sprint 2's engineering, are merged: CPU and CUDA engines with the equivalence tests and the
benchmark, the job API with limits and idempotency, the web map in English and Bulgarian with
accessibility, the Kresna tile, the observed 2017 perimeter, the local one-command stack and the
English report draft. The sprint goals above are therefore re-cut around what is left: deployment,
distributed workers, the Bulgarian deliverables and the optional animation.

## Execution plan from 10 November

Linear holds the order, the owners and the due dates. This section explains the shape.

```
Maintainer        M-20 VM, domain, tailnet ──┐          M-19 homelab check ──┐
                                             │                               │
Codex   T-045 outputs in PostgreSQL ─▶ T-046 queue rules ─▶ T-014 deploy ─▶ T-023 smoke test
                                                              │
                                                              ├─▶ T-024 laptop GPU worker ─▶ T-047 homelab worker
                                                              └─▶ T-016 final docs pass (after the freeze)

Maintainer        approve redesign PR #79 (T-041) ──┐
                                                    │
Claude  (web)     T-018 bounds on the map ─▶ T-048 simulation length ─▶ T-053 animation
Claude  (sim)     T-051 arrival time: ADR, then engine ─▶ [Codex T-052 API] ─▶ T-053
Claude  (docs)    T-011b Kresna comparison ─▶ T-049 Bulgarian report ─▶ T-050 brochure ─▶ T-015 fact pass
```

| Date | Milestone |
|------|-----------|
| 12 Nov | T-045 merged |
| 13 Nov | M-20 done (VM, domain, tailnet). T-051 ADR pull request open |
| 14 Nov | T-046 merged |
| 17 Nov | T-014: the site is live. T-048 merged |
| 18 Nov | T-023 uptime watch running. T-051 engine merged (hard gate: 20 Nov) |
| 20 Nov | T-024: a public run computed on the RTX 5050 |
| 24 Nov | T-047: a public run computed on the GTX 1660. T-049 report draft |
| 26 Nov | T-050 brochure. T-053 animation (hard gate: 27 Nov) |
| 27 Nov | No optional work starts after today |
| 1 Dec | Feature freeze review (M-15) |
| 2–3 Dec | T-015, T-016, M-10, M-11, M-12, M-13 |
| 4 Dec | M-14 submit |

**Cut order if time runs short:** issues labelled Optional, then the arrival-time work
(T-051 to T-053), then the homelab worker (T-047), then T-011b. Deployment, the laptop GPU
worker, the Bulgarian report and the brochure are never cut.

## Machines

| Machine | Role | State on 10 November |
|---------|------|----------------------|
| VM (EU region) | Public site, PostgreSQL, CPU worker | Not created yet (M-20) |
| Laptop, RTX 5050 (`sm_120`), Windows 11 | GPU worker, GPU CI runner, presentation | Unplugged; GPU not visible; CI runner offline |
| Homelab, GTX 1660 (`sm_75`), Linux | Backup GPU worker | Powered off; SSH login denied on 9 November (M-19) |

Work that needs a GPU machine says so in its issue. Everything else is written so that it does
not: the GPU CI job runs only when an engine input changes (`docs/runbook.md`, "GPU tests in CI").

## Risk register

| Risk | Likelihood | Impact | Response |
|------|-----------|--------|----------|
| M-20 is late (no VM, no domain) | Medium | High | It is the head of the critical path. Deployment files are written and built in CI before the VM exists; the local stack is the fallback demo |
| Laptop unavailable or unstable on judging day | Medium | High | VM CPU worker always on; homelab GTX 1660 worker; local stack on the laptop; backup video (ADR-0018, section 9) |
| Homelab stays unreachable | Medium | Medium | The site works without it; T-047 is cut and the report names one GPU machine |
| A landscape rebuilt on another platform fails its checksum | Medium | Medium | Workers verify checksums and skip a bad landscape (ADR-0019); copy the rasters from a host where they verify |
| Arrival-time work runs late and touches two contracts | Medium | Medium | Date gates on 13, 20 and 27 November; cancelled as a whole if a gate is missed |
| Redesign PR #79 waits for approval and blocks all web work | Medium | Medium | The maintainer's first action; web tasks are queued behind it in Linear |
| CUDA results diverge from CPU | Low | Medium | Equivalence tests and documented tolerance; CPU remains the reference |
| Scope creep | High | High | Feature freeze 1 Dec; scope boundary above; cut order |
| Agent output drifts from contracts | Medium | Medium | Contract tests; CODEOWNERS on contracts; reviews |
| Land cover mapping to fuel classes is wrong | High | Medium | Documented as an assumption; sensitivity note in the report |
| Bulgarian texts drift from the fact-checked English report | Medium | Medium | English first, same pull request (ADR-0020); T-015 fact pass; M-10 approval |

## Decisions

All decisions are recorded as ADRs. The index is `docs/decisions/README.md`.

Decided on 10 November 2026: deployment topology (ADR-0018), run outputs in PostgreSQL and the
queue rules for remote workers (ADR-0019), Bulgarian deliverables (ADR-0020), the Kresna
comparison goes ahead (M-09), the animation goes ahead with date gates (M-16), a gated
simulation length control (T-048).

## Open items for the maintainer

In order. Each has a Linear issue with the steps.

1. **PR #79 (T-041):** approve or comment on the redesign screenshots. All web work waits on it.
2. **M-20:** create the VM, register the domain, join the tailnet.
3. **Laptop:** plug it in and start the GPU CI runner before an engine change is merged, and
   for T-024.
4. **M-19:** power on the homelab, restore the SSH login, run the GTX 1660 check.
5. **M-07:** review the prototype demo. **M-02:** protect `main`.
6. **M-01:** the remaining questions from the regulations text.
7. **M-17 and M-18:** decide whether the repository goes private at all. The recommendation is
   to keep it public; see the comment on M-17.
