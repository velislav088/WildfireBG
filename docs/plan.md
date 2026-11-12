# Project plan: WildfireBG

Single source of truth for scope, schedule and decisions. Decisions are in `docs/decisions/`.
Progress is in `checkpoints/`. Tasks and dates are in Linear (project "WildfireBG: tournament build"); briefs are in `agents/tasks/`.

Last revised: 12 November 2026 (state review; see `checkpoints/2026-11-12-claude-planning.md`). The
plan itself was set on 10 November (`checkpoints/2026-11-10-claude-planning.md`).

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

**Where the project stands on 12 November.** Sprint 0 ends today with its exit criterion met.
Merged by 10 November: CPU and CUDA engines with the equivalence tests and the benchmark, the job
API with limits and idempotency, the redesigned web map in English and Bulgarian with landscape
bounds and the simulation length control, the Kresna tile and the comparison with the 2017 fire,
the arrival-time raster in the engine, the Bulgarian report, the brochure and the local
one-command stack. Claude Code's lane is ahead of its dates. **The critical path has not started:**
no pull request exists for T-045, which is due today, and M-20 (the VM) is due tomorrow. What is
left is deployment, the distributed workers, the two GPU machines as workers, the animation's API
and web halves, and the final passes.

## Execution plan from 12 November

Linear holds the order, the owners and the due dates. This section explains the shape.

```
Maintainer        M-20 VM, domain, tailnet ──┐          M-19 homelab check ──┐
                                             │                               │
Codex   T-045 outputs in PostgreSQL ─▶ T-046 queue rules ─▶ T-014 deploy ─▶ T-023 smoke test
              │                                               │
              │                                               ├─▶ T-024 laptop GPU worker ─▶ T-047 homelab worker
              │                                               └─▶ T-016 final docs pass (after the freeze)
              └─▶ T-052 arrival-time API ─▶ [Claude T-053 animation]

Claude  (sim)     T-042 record the GTX 1660 result (after M-19)
Claude  (web)     T-053 animation (after T-052); optional T-034 to T-037 until 27 Nov
Claude  (docs)    T-022 and T-026 wait for the maintainer's read-through ─▶ T-015 fact pass
```

Done since 10 November and no longer drawn: the redesign (T-041), T-018, T-048, T-051, T-011b,
T-040, T-049, T-050 and T-054.

| Date | Milestone | State on 12 November |
|------|-----------|----------------------|
| 12 Nov | T-045 merged | **Not started.** First Codex task; every day it slips moves T-046 and T-014 |
| 13 Nov | M-20 done (VM, domain, tailnet) | Open |
| 13 Nov | T-051 ADR pull request open (animation gate 1) | Met on 10 Nov (#115) |
| 14 Nov | T-046 merged | Blocked by T-045 |
| 17 Nov | T-014: the site is live | Blocked by T-045 and T-046; needs M-20 to go live |
| 17 Nov | T-048 merged | Met on 10 Nov (#117) |
| 18 Nov | T-023 uptime watch running | Blocked by T-014 |
| 18 Nov | T-051 engine merged (animation gate 2, hard gate 20 Nov) | Met on 10 Nov (#120) |
| 20 Nov | M-19: GTX 1660 check result recorded (T-042) | Homelab reachable; the check has not run |
| 20 Nov | T-024: a public run computed on the RTX 5050 | Blocked by T-014 |
| 22 Nov | T-052 arrival-time API | Blocked by T-045 |
| 24 Nov | T-047: a public run computed on the GTX 1660 | Blocked by M-19 and T-024 |
| 24 Nov | T-049 report draft | Met on 10 Nov (#119) |
| 26 Nov | T-050 brochure | Met on 10 Nov (#122) |
| 26 Nov | T-053 animation (animation gate 3, hard gate 27 Nov) | Blocked by T-052 |
| 27 Nov | No optional work starts after today | |
| 1 Dec | Feature freeze review (M-15) | |
| 2–3 Dec | T-015, T-016, M-10, M-11, M-12, M-13 | |
| 4 Dec | M-14 submit | |

**Cut order if time runs short:** issues labelled Optional, then the arrival-time work
(T-051 to T-053), then the homelab worker (T-047), then T-011b. Deployment, the laptop GPU
worker, the Bulgarian report and the brochure are never cut.

## Machines

| Machine | Role | State on 12 November |
|---------|------|----------------------|
| VM (EU region) | Public site, PostgreSQL, CPU worker | Not created yet (M-20, due 13 November) |
| Laptop, RTX 5050 (`sm_120`), Windows 11 | GPU worker, GPU CI runner, presentation | On mains power. `nvidia-smi` shows the card (driver 621.14). A fresh CUDA build of `main` passes every `gpu` test, the Kresna scenario included. The CI runner `wildfirebg-rtx5050` is **offline**: it is a console process, not a service, and it stopped with the last reboot or logoff. It is started by hand with the runner's helper script |
| Homelab, GTX 1660 (`sm_75`), Linux | Backup GPU worker | Powered on and on the tailnet (`tailscale ping homelab` answers directly in 1 ms). **Not checked:** an agent session has no SSH login, and nobody has confirmed that the NVIDIA driver and the CUDA toolkit (`nvcc`) work there. The check is M-19 |

A machine that is switched on is not yet a machine that works. The laptop GPU counts as available
for a merge only when the runner is online; the homelab GPU counts as available only after the
M-19 check has passed (`agents/shared/linear-workflow.md`, "Things an issue may be waiting for").

Work that needs a GPU machine says so in its issue. Everything else is written so that it does
not: the GPU CI job runs only when an engine input changes (`docs/runbook.md`, "GPU tests in CI").

## Risk register

| Risk | Likelihood | Impact | Response |
|------|-----------|--------|----------|
| T-045 and T-046 start late (no Codex session since 10 November) | High | High | T-045 was due on 12 November. It is the first Codex task of the next session and needs no machine. Each day of delay moves T-046 (14 November) and T-014 (17 November) by the same amount |
| M-20 is late (no VM, no domain) | Medium | High | It is the head of the critical path. Deployment files are written and built in CI before the VM exists; the local stack is the fallback demo |
| Laptop unavailable or unstable on judging day | Medium | High | VM CPU worker always on; homelab GTX 1660 worker; local stack on the laptop; backup video (ADR-0018, section 9) |
| The homelab's CUDA toolkit is missing or does not match the driver, or the `sm_75` run fails | Medium | Medium | Run `gpu_check_sm75.sh --check-only` now, not on 20 November, so that an install or a defect has two weeks. If it cannot be fixed, T-047 is cut and the report names one GPU machine |
| A landscape rebuilt on another platform fails its checksum | Medium | Medium | Workers verify checksums and skip a bad landscape (ADR-0019); copy the rasters from a host where they verify |
| Arrival-time work runs late and touches two contracts | Medium | Medium | Date gates on 13, 20 and 27 November; cancelled as a whole if a gate is missed |
| The laptop CI runner is offline when an engine change is merged | Medium | Low | The runner does not start with the laptop. Check the runner list before such a merge; start the helper script if it is offline |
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

In order, on 12 November. Each has a Linear issue with the steps.

1. **M-19:** give the check a way to run on the homelab. Either run the four commands in the
   issue yourself, or add the laptop's public key to your user on the homelab and name the user,
   so that an agent session can run them. Run `--check-only` first: it says whether the CUDA
   toolkit is installed and usable.
2. **M-20:** create the VM, register the domain, join the tailnet. Due 13 November.
3. **A Codex session for T-045,** then T-046. Nothing on the deployment path moves before it.
4. **Laptop:** start the GPU CI runner before an engine change is merged, and for T-024.
5. **M-07:** review the prototype demo. **M-02:** protect `main`. Both are overdue.
6. **Read the report** (T-022) and mark what you cannot explain. T-026 waits for it.
7. **M-01:** the remaining questions from the regulations text.
8. **M-17 and M-18:** decide whether the repository goes private at all. The recommendation is
   to keep it public and cancel both; see the comment on M-17. M-17 was due on 11 November.
9. **PR #121:** a review record of 10 November with green checks. Merge it or close it.
