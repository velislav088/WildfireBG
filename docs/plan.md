# Project plan: WildfireBG

Single source of truth for scope, schedule and decisions. Decisions are in `docs/decisions/`.
Progress is in `checkpoints/`. Tasks and dates are in Linear (project "WildfireBG: tournament build"); briefs are in `agents/tasks/`.

Last revised: 12 November 2026, twice. The first revision was a state review
(`checkpoints/2026-11-12-claude-planning.md`). The second followed the maintainer's test of the
demo and his hosting decision (`checkpoints/2026-11-12-claude-planning-2.md`). The plan itself
was set on 10 November (`checkpoints/2026-11-10-claude-planning.md`).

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
- **A home page, one design system for the whole interface, an organised command menu, and the
  time, device and duration of every run** (T-057, T-058, T-059, T-037). Added on 12 November
  from the maintainer's test of the demo.
- One synthetic landscape and one real Bulgarian tile (Kresna Gorge).
- A public deployment at `wildfirebg.app`, on the maintainer's home server behind a tunnel, with
  a CPU worker and GPU workers on the maintainer's machines (ADR-0022).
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
Maintainer        M-20 domain, Cloudflare account, tunnel ────────────┐
                                                                      ▼
Codex   (deploy)  T-014 files (written now) ─▶ T-014 live on the homelab ─▶ T-023 smoke test, uptime
                                  ▲                                   ├─▶ T-024 laptop GPU worker ─▶ T-047 homelab GPU worker
                                  │ merged after T-046                └─▶ T-016 final docs pass (after the freeze)
Claude  (api)     T-045 outputs ─▶ T-046 queue rules
                        └─▶ T-052 arrival-time API ─────────────────────────────────────────┐
                                                                                            ▼
Claude  (web)     T-057 design system ─▶ T-058 home page ─▶ T-059 command menu ─▶ T-037 run details ─▶ T-053 animation

Claude  (docs)    T-022 and T-026 wait for the read-through ─▶ T-015 fact pass
Codex   (ci)      T-056 runner at logon; T-055 held Dependabot updates (after T-046)
```

**Three paths at once.** Claude Code works on two paths that share no file: the API path
(`api/`) and the web path (`web/`). They can be two sessions in two worktrees. Codex works on
the deployment path (`deploy/`, workers, CI). The web tasks are in one chain because they edit
the same files (`App.tsx`, `styles.css`, the locale files). T-053 needs both Claude paths: T-052
from the API path and T-037 from the web path.

**Assignment from 12 November.** The maintainer asked for more of the remaining work to go to
Claude Code and for both agents to work at once. Claude Code takes the API half of the critical
path (T-045, T-046, T-052) as a lane takeover, and Codex reviews it. Codex starts the deployment
files (T-014) the same day instead of waiting for T-046. The table is in `agents/README.md`.

**Merging.** Until 4 December an agent may merge on green checks and a review from the other
agent; documentation-only pull requests on green checks alone (`agents/README.md`, "Merging until
4 December").

Done and no longer drawn: the redesign (T-041), T-018, T-048, T-051, T-011b, T-040, T-049, T-050,
T-054, and from 12 November T-042 and the comparison result in the presentation files.

| Date | Milestone | State on 12 November |
|------|-----------|----------------------|
| 12 Nov | T-045 merged | In review (#127). Waits for Codex's review |
| 14 Nov | M-20 done (domain, Cloudflare account, tunnel) | Open. The maintainer chose `wildfirebg.app` and the home server on 12 November |
| 14 Nov | T-046 merged | Claude Code, after T-045 |
| 17 Nov | T-014: the site is live | Codex writes the files now; merge after T-046; needs M-20 to go live |
| 17 Nov | T-057: design system, map app restyled | Claude Code, ready to start |
| 18 Nov | T-023 uptime watch running | Blocked by T-014 |
| 19 Nov | T-058: home page | After T-057 |
| 20 Nov | T-059: command menu | After T-058 |
| 20 Nov | T-024: a public run computed on the RTX 5050 | Blocked by T-014 |
| 21 Nov | T-037: time, device and duration of a run | After T-059 |
| 22 Nov | T-052 arrival-time API | Claude Code, after T-045 |
| 24 Nov | T-047: a public run computed on the GTX 1660 | Blocked by T-024 |
| 24 Nov | Host review: stay on the home server or rent a VM (ADR-0022, section 6) | Needs the uptime numbers from T-023 |
| 26 Nov | T-053 animation (animation gate 3, hard gate 27 Nov) | Blocked by T-052 and T-037 |
| 27 Nov | No optional work starts after today | |
| 1 Dec | Feature freeze review (M-15) | |
| 2–3 Dec | T-015, T-016, M-10, M-11, M-12, M-13 | |
| 4 Dec | M-14 submit | |

The animation gates of 13 and 20 November were met on 10 November (#115, #120).

**If the web chain runs late.** T-053 has a hard gate on 27 November. If T-037 is not merged by
22 November, T-053 starts without it and T-037 follows.

**Cut order if time runs short:** issues labelled Optional, then the recent-runs list in T-037
(the timestamp stays), then the arrival-time work (T-052, T-053), then the homelab GPU worker
(T-047), then the command menu (T-059). Deployment, the laptop GPU worker, the design system, the
home page, the Bulgarian report and the brochure are never cut.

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
| The web chain is long: five tasks in a row, the animation last | Medium | Medium | Dates for each; the rule above lets T-053 start without T-037; the cut order names what goes first |
| A new visual direction misses what the maintainer wants | Medium | Medium | T-057 posts screenshots on its issue before T-058 starts; his comments become a follow-up, not a restart |
| The API path (T-045, T-046) slips | Medium | High | T-045 is in review on its due date. Codex writes T-014 in parallel, so a slip delays only the merge of the deployment files |
| Two agents in `api/` and `deploy/` at once collide | Low | Medium | The paths share no file. Codex reviews every `api/` pull request by Claude Code before its own task |
| M-20 is late (no domain, no tunnel) | Medium | High | It is the head of the deployment path. The files are written and built in CI before it is done; the local stack is the fallback demo |
| Laptop unavailable or unstable on judging day | Medium | High | The homelab serves the site and has its own GPU; the video covers a total failure (ADR-0022, section 5) |
| The homelab's CUDA toolkit lives in a home directory, not on the default `PATH` | Medium | Low | T-047's service file sets `PATH` and `LD_LIBRARY_PATH` to `~/cuda-12.9`, or the maintainer installs the toolkit system-wide |
| A landscape rebuilt on another platform fails its checksum | Medium | Medium | Workers verify checksums and skip a bad landscape (ADR-0019); copy the rasters from a host where they verify |
| Arrival-time work runs late and touches two contracts | Medium | Medium | The last gate is 27 November; cancelled as a whole if it is missed |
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

- The public site runs on the home server behind a tunnel, at `wildfirebg.app`; no VM for now
  (ADR-0022, amends ADR-0018).
- Agents may merge until 4 December (`agents/README.md`, "Merging until 4 December").
- More of the work goes to Claude Code; the assignment is in `agents/README.md`.
- The interface gets a design system: Apple's Human Interface Guidelines as the design language
  and Radix Colors as the colour system (T-057, recorded in `web/DESIGN.md` when it is done).
- A home page, an organised command menu and the time of each run are in scope.

## Open items for the maintainer

In order, on the evening of 12 November. Each has a Linear issue with the steps.

1. **M-20:** register `wildfirebg.app`, add it to a free Cloudflare account, create the tunnel.
   Due 14 November. It is the only thing on the deployment path that waits for you.
2. **Keep the home server on,** and set it to power on after a power cut (a BIOS setting). The
   public site is down whenever it is.
3. **Start the sessions.** Two Claude Code sessions (the API path and the web path) and one Codex
   session. The prompts are in `agents/prompts/`.
4. **Look at the T-057 screenshots** when they appear on its issue, and say what you would
   change. The work does not wait for you.
5. **Laptop runner:** it is online now. Start it again after a reboot until T-056 is merged.
6. **M-02:** protect `main`. Overdue.
7. **Read the report** (T-022) and mark what you cannot explain. T-026 waits for it.
8. **M-01:** the remaining questions from the regulations text.
9. **M-17 and M-18:** decide whether the repository goes private at all. The recommendation is
   to keep it public and cancel both; see the comment on M-17.
10. **M-21:** the housekeeping answers, and **PR #121:** merge it or close it.
11. **Optional:** paste the output of `sudo ufw status verbose` from the home server on M-20, to
    have its firewall rules reviewed.
