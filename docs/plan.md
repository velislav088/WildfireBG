# Project plan: WildfireBG

Single source of truth for scope, schedule and decisions. Decisions are in `docs/decisions/`.
Progress is in `checkpoints/`. Tasks and dates are in Linear (project "WildfireBG: tournament build"); briefs are in `agents/tasks/`.

Last revised: 12 November 2026, three times. The first revision was a state review
(`checkpoints/2026-11-12-claude-planning.md`). The second followed the maintainer's test of the
demo and his hosting decision (`checkpoints/2026-11-12-claude-planning-2.md`). The third
corrected two things he then made clear: what he meant by a timestamp, and that the name and
the domain are not decided (`checkpoints/2026-11-12-claude-planning-3.md`). The plan itself was
set on 10 November (`checkpoints/2026-11-10-claude-planning.md`).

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
- **A home page, one design system for the whole interface and an organised command menu**
  (T-057, T-058, T-059). Added on 12 November from the maintainer's test of the demo.
- **Watching the fire grow:** a time slider and an animation, the burned area at each moment
  and a growth chart (T-052, T-053). The maintainer named this on 12 November as what he wants
  to see. Moments are shown in steps, and in approximate minutes only if the ADR of T-060 is
  approved.
- One synthetic landscape and one real Bulgarian tile (Kresna Gorge).
- A public deployment on the maintainer's home server behind a tunnel, with a CPU worker and GPU
  workers on the maintainer's machines (ADR-0022). The domain is registered once the project's
  name is confirmed (M-22).
- Comparison with the Kresna Gorge fire of August 2017, reported honestly (T-011b).
- Report and brochure in Bulgarian, presentation, demo video.

**Out of scope (named as future work)**

- Operational forecasting, live weather, historical wind, spotting, crown fire, Rothermel
  and FARSITE integration, per-cell moisture, accounts, multi-region support.

## Schedule

| Sprint | Dates | Goal | Exit criterion |
|--------|-------|------|----------------|
| 0 | 8–12 Nov | Foundation and CPU engine | Repo, CI, contracts and CPU engine produce a raster from a request. **Met** |
| 1 | 13–22 Nov | Remote workers, public deployment, and the interface the maintainer asked for | The site is live at its public HTTPS address; a run from it is computed on a GPU worker and on the CPU worker when no GPU is online; the site opens on a home page and uses one design system |
| 2 | 23 Nov – 1 Dec | Second GPU worker, animation, deliverables, polish | Both GPU machines proven as workers; animation merged or cut; Bulgarian report and brochure final drafts; feature freeze on 1 Dec |
| 3 | 2–4 Dec | Freeze and rehearsal | Docs final, demo video recorded, presentation rehearsed, project submitted |

Feature freeze on **1 December**. Anything not done is named as future work, not
rushed in on 3 December.

**Where the project stands on the evening of 12 November.** Sprint 0 ended with its exit
criterion met. On `main`: CPU and CUDA engines with the equivalence tests and the benchmark, the
job API with limits and idempotency, the redesigned web map in English and Bulgarian, the Kresna
tile and the comparison with the 2017 fire, the arrival-time raster in the engine, the Bulgarian
report, the brochure, the local one-command stack, and from today the GTX 1660 result and the
presentation files with the real comparison result. Both GPUs passed their checks today. T-045
(run outputs in PostgreSQL) is in review. What is left: the queue rules, deployment on the home
server, the two GPU machines as workers, the interface work, the animation's API and web halves,
and the final passes.

## Can the project be started with one command?

Yes, after a one-time setup. `./scripts/dev/demo.ps1 start` (or `demo.sh` on Linux) starts
PostgreSQL, the API, a worker and the web app, and prints the address. The setup (a Python
environment, `npm ci`, the engine build and PostgreSQL binaries) is in the README's quick start
since 12 November. T-014 adds a second way that needs only Docker: one command from a fresh
clone.

## Execution plan from 12 November

Linear holds the order, the owners and the due dates. This section explains the shape.

```
Maintainer        M-20 Cloudflare account, tunnel ──┐   M-22 name, then domain ──┐
                                                    ▼                            ▼
Codex   (deploy)  T-014 files (written now) ─▶ T-014 on the homelab, tailnet only ─▶ public ─▶ T-023 uptime watch
                                  ▲                 ├─▶ T-024 laptop GPU worker ─▶ T-047 homelab GPU worker
                                  │ merged after    └─▶ T-016 final docs pass (after the freeze)
                                  │ T-046
Claude  (api)     T-045 outputs ─▶ T-046 queue rules ─▶ T-052 arrival-time API ──┐
                                                                                 ▼
Claude  (web)     T-057 design system ─▶ T-058 home page ─▶ T-053 watch the fire grow ─▶ T-059 command menu

Claude  (model)   T-060 approximate time scale (an ADR the maintainer approves) ┄┄▶ the time label of T-053
Claude  (docs)    T-022 and T-026 wait for the read-through ─▶ T-015 fact pass
Codex   (ci)      T-056 runner at logon; T-055 held Dependabot updates (after T-046)
```

**Three paths at once.** Claude Code works on two paths that share no file: the API path
(`api/`) and the web path (`web/`). They can be two sessions in two worktrees. Codex works on
the deployment path (`deploy/`, workers, CI). The web tasks are in one chain because they edit
the same files (`App.tsx`, `styles.css`, the locale files). T-053 needs both Claude paths: T-052
from the API path and T-058 from the web path. T-060 is a short model task for the API-path
session, between T-046 and T-052.

**Assignment from 12 November.** The maintainer asked for more of the remaining work to go to
Claude Code and for both agents to work at once. Claude Code takes the API half of the critical
path (T-045, T-046, T-052) as a lane takeover, and Codex reviews it. Codex starts the deployment
files (T-014) the same day instead of waiting for T-046. The table is in `agents/README.md`.

**Merging.** Until 4 December an agent may merge on green checks and a review from the other
agent; documentation-only pull requests on green checks alone (`agents/README.md`, "Merging until
4 December").

**Going public in two steps.** The name and the domain are not decided (M-22). Until they are,
the site runs on the home server and is reachable over the tailnet only: enough to build and
test the deployment and both GPU workers. When the domain and the tunnel exist, two variables
are set and the same files go public.

Done and no longer drawn: the redesign (T-041), T-018, T-048, T-051, T-011b, T-040, T-049, T-050,
T-054, and from 12 November T-042 and the comparison result in the presentation files.

| Date | Milestone | State on 12 November |
|------|-----------|----------------------|
| 12 Nov | T-045 merged | In review (#127). Waits for Codex's review |
| 14 Nov | T-046 merged | Claude Code, after T-045 |
| 16 Nov | M-20 done (Cloudflare account, tunnel) | Open. Needs no domain |
| 17 Nov | T-014: the site runs on the homelab, reachable over the tailnet | Codex writes the files now; merge after T-046 |
| 17 Nov | T-057: design system, map app restyled | Claude Code, ready to start |
| 17 Nov | T-060: the time-scale ADR is open for the maintainer | Claude Code, ready to start |
| 18 Nov | T-052 arrival-time API (moved from 22 Nov) | Claude Code, after T-046 |
| 19 Nov | M-22: the name is decided and the domain registered | Open. The latest useful date |
| 19 Nov | T-058: home page | After T-057 |
| 20 Nov | The site is public on its domain; T-023 uptime watch running | Needs M-20, M-22 and T-014 |
| 20 Nov | T-024: a run from the site computed on the RTX 5050 | Blocked by T-014 |
| 24 Nov | T-053: watch the fire grow (hard gate 27 Nov) | After T-052 and T-058 |
| 24 Nov | T-047: a run from the site computed on the GTX 1660 | Blocked by T-024 |
| 24 Nov | Host review: stay on the home server or rent a VM (ADR-0022, section 6) | Needs uptime numbers; moves if the site goes public late |
| 26 Nov | T-059: command menu | After T-053 |
| 27 Nov | No optional work starts after today (T-037, T-034 to T-036) | |
| 1 Dec | Feature freeze review (M-15) | |
| 2–3 Dec | T-015, T-016, M-10, M-11, M-12, M-13 | |
| 4 Dec | M-14 submit | |

The animation gates of 13 and 20 November were met on 10 November (#115, #120).

**Cut order if time runs short:** issues labelled Optional (T-037 is one again), then the
homelab GPU worker (T-047), then the command menu (T-059), then the growth chart of T-053 (the
slider, the animation and the area number stay). Deployment, the laptop GPU worker, the design
system, the home page, watching the fire grow, the Bulgarian report and the brochure are never
cut. If T-052 or T-053 misses 27 November, the planning session of that day decides with the
maintainer; it is no longer cancelled automatically.

## Machines

| Machine | Role | State on 12 November |
|---------|------|----------------------|
| Homelab, GTX 1660 (`sm_75`), Ubuntu 24.04 | **Public site** (web, API, PostgreSQL, CPU worker, tunnel) and GPU worker | On, and on the tailnet; the laptop's key is accepted for the maintainer's user. Docker 29.8.0 and Compose v5.5.1 are installed. `ufw` is active. About ten unrelated containers run there and publish ports; the WildfireBG stack publishes none (ADR-0022). The CUDA toolkit is in the home directory (`~/cuda-12.9`, toolkit 12.9.1, no sudo), with numpy in `~/wf-venv`. The CUDA check passed: every `gpu` test, and CPU and CUDA agree exactly. Nothing of WildfireBG runs there yet (T-014, T-047) |
| Laptop, RTX 5050 (`sm_120`), Windows 11 | GPU worker, GPU CI runner, presentation, offline fallback | On mains power. A fresh CUDA build of `main` passes every `gpu` test. The CI runner `wildfirebg-rtx5050` was started by the maintainer and is online. It is a console process, not a service: it stops with a reboot or a logoff until T-056 is done |
| VM | None, for now | Not rented (ADR-0022). The fallback if the home server proves unreliable; reviewed on 24 November |

A machine that is switched on is not yet a machine that works. The laptop GPU counts as available
for a merge only when the runner is online (`agents/shared/linear-workflow.md`, "Things an issue
may be waiting for").

Work that needs a GPU machine says so in its issue. Everything else is written so that it does
not: the GPU CI job runs only when an engine input changes (`docs/runbook.md`, "GPU tests in CI").

## Risk register

| Risk | Likelihood | Impact | Response |
|------|-----------|--------|----------|
| The home server, home power or home internet is down during judging | Medium | High | The public site depends on it (ADR-0022). The uptime watch (T-023) measures it from 18 November; the host is reviewed on 24 November and a VM takes the same files. The laptop's local stack and the video are the fallbacks on the day |
| Another service on the home server fills the disk or the memory | Low | High | The stack has its own Compose project and volumes. The runbook's "The site is down" lists it as a cause. 179 GB of disk and 9 GB of memory were free on 12 November |
| The web chain is long: four tasks in a row | Medium | Medium | Dates for each. T-053, which the maintainer most wants, is third and not last; the command menu follows it |
| The project's name and domain are decided late (M-22) | Medium | High | The site runs on the tailnet until then, so no build work waits. The web tasks keep the product name in one place. After 24 November a new name means redoing finished pages of the report and the brochure |
| Minutes on the time slider claim more than the model knows | Medium | Medium | T-060 puts the scale, its one source and its limits in an ADR that the maintainer approves. Shown with "≈" and next to the step count, or not shown |
| A new visual direction misses what the maintainer wants | Medium | Medium | T-057 posts screenshots on its issue before T-058 starts; his comments become a follow-up, not a restart |
| The API path (T-045, T-046) slips | Medium | High | T-045 is in review on its due date. Codex writes T-014 in parallel, so a slip delays only the merge of the deployment files |
| Two agents in `api/` and `deploy/` at once collide | Low | Medium | The paths share no file. Codex reviews every `api/` pull request by Claude Code before its own task |
| M-20 or M-22 is late (no tunnel, no domain) | Medium | High | Nothing is public without both. The files are written, built in CI and run on the tailnet before; the local stack is the fallback demo |
| Laptop unavailable or unstable on judging day | Medium | High | The homelab serves the site and has its own GPU; the video covers a total failure (ADR-0022, section 5) |
| The homelab's CUDA toolkit lives in a home directory, not on the default `PATH` | Medium | Low | T-047's service file sets `PATH` and `LD_LIBRARY_PATH` to `~/cuda-12.9`, or the maintainer installs the toolkit system-wide |
| A landscape rebuilt on another platform fails its checksum | Medium | Medium | Workers verify checksums and skip a bad landscape (ADR-0019); copy the rasters from a host where they verify |
| Arrival-time work runs late and touches two contracts | Medium | High | T-052 moved to 18 November and T-053 to 24 November, three days before the gate of 27 November. The contract change of T-052 needs the maintainer's approval on its pull request |
| The laptop CI runner is offline when an engine change is merged | Medium | Low | Check the runner list before such a merge; start the helper script if it is offline. T-056 makes it start at logon |
| CUDA results diverge from CPU | Low | Medium | Equivalence tests and documented tolerance; CPU remains the reference |
| Scope creep | High | High | Feature freeze 1 Dec; scope boundary above; cut order. The four interface tasks of 12 November are the last additions |
| Agent output drifts from contracts | Medium | Medium | Contract tests; CODEOWNERS on contracts; reviews |
| Land cover mapping to fuel classes is wrong | High | Medium | Documented as an assumption; sensitivity note in the report |
| Bulgarian texts drift from the fact-checked English report | Medium | Medium | English first, same pull request (ADR-0020); T-015 fact pass; M-10 approval |

## Decisions

All decisions are recorded as ADRs. The index is `docs/decisions/README.md`.

Decided on 10 November 2026: deployment topology (ADR-0018), run outputs in PostgreSQL and the
queue rules for remote workers (ADR-0019), Bulgarian deliverables (ADR-0020), the Kresna
comparison goes ahead (M-09), the animation goes ahead with date gates (M-16), a gated
simulation length control (T-048).

Decided on 12 November 2026:

- The public site runs on the home server behind a tunnel; no VM for now (ADR-0022, amends
  ADR-0018). A free Cloudflare account is acceptable to the maintainer.
- **Not decided:** the project's name and its domain (M-22). ADR-0022 names a domain; that part
  is open again, and its status line says so.
- Agents may merge until 4 December (`agents/README.md`, "Merging until 4 December").
- More of the work goes to Claude Code; the assignment is in `agents/README.md`.
- The interface gets a design system: Apple's Human Interface Guidelines as the design language
  and Radix Colors as the colour system (T-057, recorded in `web/DESIGN.md` when it is done).
- A home page and an organised command menu are in scope.
- Watching the fire grow, with its size at each moment, is in scope and is not cut early. Whether
  moments are shown in approximate minutes is decided in the ADR of T-060.

## Open items for the maintainer

In order, on the evening of 12 November. Each has a Linear issue with the steps.

1. **Start the sessions.** Two Claude Code sessions (the API path and the web path) and one Codex
   session. The prompts are in `agents/prompts/`.
2. **M-20:** create a free Cloudflare account and the tunnel. About ten minutes, and it needs no
   domain. Only you can do it: it needs your e-mail and a password.
3. **M-22:** decide the project's name, then register the domain. The latest useful date is
   19 November. Nothing is public before this and M-20.
4. **Approve or reject the ADR of T-060** when its pull request is open: may the time slider
   show approximate minutes, and with which words.
5. **Approve the contract change of T-052** on its pull request (one optional route and one
   optional field in `docs/api.md`).
6. **Keep the home server on** (you confirmed this), and set it to power on after a power cut.
7. **Look at the T-057 screenshots** when they appear on its issue. The work does not wait.
8. **Laptop runner:** it is online now. Start it again after a reboot until T-056 is merged.
9. **M-02:** protect `main`. Overdue.
10. **Read the report** (T-022) and mark what you cannot explain. T-026 waits for it.
11. **M-01:** the remaining questions from the regulations text.
12. **M-17 and M-18:** decide whether the repository goes private at all. The recommendation is
    to keep it public and cancel both; see the comment on M-17.
13. **M-21:** the housekeeping answers, and **PR #121:** merge it or close it.
14. **Still open from 12 November:** may agents use `sudo` on the home server (the reboot test,
    the worker service), or do you run those steps? Until you say, they are written out for you.
