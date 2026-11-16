# Project plan: WildfireBG

Single source of truth for scope, schedule and decisions. Decisions are in `docs/decisions/`.
Progress is in `checkpoints/`. Tasks and dates are in Linear (project "WildfireBG: tournament build"); briefs are in `agents/tasks/`.

Last revised: 16 November 2026, after the maintainer supplied the regulations text and answered
the planning questions (`checkpoints/2026-11-16-claude-planning.md`). Two things changed the
plan. The registration closes on 29 November, so everything a juror can see must be finished a
week earlier than planned. And the maintainer said the product feels hollow and must show its
complexity and what makes it different. Earlier revisions: 12 November, three times
(`checkpoints/2026-11-12-claude-planning.md`, `-planning-2.md`, `-planning-3.md`). The plan was
set on 10 November (`checkpoints/2026-11-10-claude-planning.md`).

## Pitch

A browser tool where you click a point on a map of Bulgaria, set the wind, and see where
a fire is likely to spread, computed by thousands of randomized simulations on GPUs in more
than one machine.

## Tournament

Facts from the regulations text (read on 16 November 2026; the full list is in the comment on
M-01 in Linear) and from the maintainer's answers of the same day.

- **Event:** Национален есенен турнир по информационни технологии „Джон Атанасов“, school year
  2026/2027, Sofia, 4 to 6 December 2026. Category 3, "Разпределени приложения" (grades 11 and
  12). One author, one mentor.
- **Registration:** on the host school's site, in Bulgarian, **by 29 November**. It needs a shared
  link that holds all project material: source code, executables, documentation, presentation.
  The source code is a condition for admission. Our day is **28 November**.
- **Reachable:** the project must be published on the internet and reachable before and during
  the tournament. Treat the site as judged from 29 November.
- **Defence:** **15 minutes including the questions**, from the maintainer's laptop, with a
  projector. The schedule is published by 1 December; the maintainer expects 5 December. Plan
  9 minutes of talk and live demo and 5 minutes of questions.
- **Paper folder at the venue:** one labelled flash drive with the final version, the
  documentation (at most five A4 sheets) and one brochure in separate pockets, and the signed
  declaration of Appendix 4. Before the tournament: the declaration of informed consent to the
  school's director.
- **Documentation format (Appendix 1):** the sections ТЕМА, АВТОРИ, РЪКОВОДИТЕЛ and РЕЗЮМЕ 4.1 to
  4.7; A4, Times New Roman, 12 pt, line spacing 1.5; illustrations from the interface; the file
  is named after the project. The Bulgarian report of T-049 does not follow this yet (T-081).
- **Test accounts:** the category's text requires test accounts for all main roles. The project
  had no roles. T-074 proposes a small operator role; the maintainer can cancel it.
- **Scoring, 100 points:** general characteristics 20 (originality, complexity, completeness,
  applicability, new technology), design 25 (technologies, architecture, interface), implementation
  35 (code quality, speed, easy installation, security against popular attacks, error handling,
  version control, automated testing, interface quality), presentation and defence 20 (evidence
  from testing, user documentation, the documentation, advertising materials, the presentation,
  the defence).
- **The category in its own words.** It names systems for high-performance computing (parallel
  and asynchronous computation, distributed grid computing) as a variety of distributed
  applications, and REST APIs, security, interoperability and standards as its emphasis. The
  deliverables use these words where they are true.
- **AI tools:** the regulations have no rule on them. Appendix 4 has a checkbox "Програмният код
  е мое дело"; how to fill it in is the maintainer's decision with his mentor (M-25).

## Scope

**In scope for the tournament**

- CPU reference engine and CUDA engine (matching within tolerance).
- Job API and job queue, with workers on more than one machine (ADR-0018, ADR-0019).
- Web map with click-to-ignite, wind controls, a simulation length control, probability overlay,
  English and Bulgarian UI; a home page, one design system and an organised command menu
  (T-057, T-058, T-059).
- **Watching the fire grow:** a time slider and an animation, the burned area at each moment and
  a growth chart (T-052, T-053), with approximate minutes (ADR-0023, approved on 16 November).
- One synthetic landscape and the Kresna Gorge tile; the comparison with the fire of August 2017,
  reported honestly (T-011b).
- A public deployment on the maintainer's home server behind a tunnel, with a CPU worker and GPU
  workers on the maintainer's machines (ADR-0022).
- Report and brochure in Bulgarian, presentation, demo video.

**Added on 16 November.** Each item answers a line of the scoring or the maintainer's request
for more substance. They are ordered by value; the gates below say when one is cut.

- **The distributed system made visible:** a cluster API and a public cluster page (T-064,
  T-065), the worker named on every result (T-037), a wind sweep that sends eight runs to the
  workers at once and combines them (T-071), measured numbers and a rehearsed loss of a worker
  (T-038).
- **What is in the fire's path:** burned area by land cover and the settlements reached, with the
  approximate time (T-034, T-066).
- **Bulgaria-wide coverage:** a click anywhere in the country (T-068, T-069, T-070).
- **A site with content:** a guide, "how it works" and "method and validation" pages (T-067), a
  first-run guide on the map (T-061), a public API page (T-076).
- **The current wind as an input**, a wind compass and arrow (T-035).
- **Kresna 2017 again:** a fitted reconstruction beside the blind comparison, and the observed
  scar on the map (T-072, T-073).
- **A small role system:** an operator console behind a login (T-074, T-075). It reverses the
  "no accounts" answer of 10 November and waits for the maintainer's veto, not for his approval.
- **Evidence the jury scores:** a security record (T-077) and a testing record (T-078).
- **The deliverables in the required form:** the documentation per Appendix 1 (T-081), a tri-fold
  brochure (T-082), an editable deck (T-083), scripted videos (T-085), the submission package and
  the registration text (T-084), a speaker script and mock jury sessions (T-086).
- **Stretch, only if everything above is in review:** a 3D terrain replay (T-088) and an Android
  app (T-089).

**Out of scope (named as future work)**

- Operational forecasting, historical wind, spotting, crown fire, Rothermel and FARSITE
  integration, per-cell moisture, public sign-up and user accounts, drawing firebreaks.

## Schedule

| Sprint | Dates | Goal | Exit criterion |
|--------|-------|------|----------------|
| 0 | 8–12 Nov | Foundation and CPU engine | Repo, CI, contracts and CPU engine produce a raster from a request. **Met** |
| 1 | 13–22 Nov | Merge the backlog, go public, show the fire growing | The review backlog is merged; the site is public on its domain; a run from it is computed on each GPU worker, and on the CPU worker when no GPU is online; the home page, the design system and the animation are merged; the cluster API exists |
| 2 | 23–27 Nov | The features that show what the system does, and the deliverables | Fire's path, wind sweep, cluster page and coverage are merged or cut; documentation, brochure and deck are drafted; the repository is public. **Feature freeze on 27 November** |
| 3 | 28 Nov – 5 Dec | Register, prove, rehearse | Registered on 28 November; the site is proven for the judging window; videos made; the defence rehearsed in mock sessions; the paper folder ready |

After the freeze only fixes are merged. Anything not done is named as future work.

**Where the project stands on 16 November.** Nothing has merged since 12 November. Eleven
project pull requests are open and green: the queue rules (#136), the arrival-time route (#139),
the time-scale ADR (#138), the design system (#131), the home page (#134), the deployment files
(#133, draft), the smoke test (#135, draft) and four documentation pull requests. The review
findings on #131, #134 and #136 are fixed and were not looked at again. The critical path is about
four days late. The Cloudflare account exists and is empty. The home server is healthy and runs
nothing of WildfireBG yet. The repository is private.

## Can the project be started with one command?

Yes, after a one-time setup. `./scripts/dev/demo.ps1 start` (or `demo.sh` on Linux) starts
PostgreSQL, the API, a worker and the web app, and prints the address. The setup (a Python
environment, `npm ci`, the engine build and PostgreSQL binaries) is in the README's quick start
since 12 November. T-014 adds a second way that needs only Docker: one command from a fresh
clone.

## Execution plan from 16 November

Linear holds the order, the owners and the due dates. This section explains the shape.

**Six lanes.** A lane is one chain of work for one session at a time. Every open issue has a lane
label in Linear. The maintainer starts a session for a lane; the session takes that lane's next
issue. Lanes share no source file, so all six can run at once.

| Lane | Agent | Order |
|------|-------|-------|
| **docs** | Claude Code | T-062 review backlog, T-063 Cloudflare, T-072 Kresna fit, T-022 and T-026, T-080 offline page, T-081 documentation, T-083 deck, T-082 brochure, T-084 package, T-015 fact pass, T-085 videos, T-086 script and mock jury |
| **map** | Claude Code | T-053 animation, T-034 fire's path, T-071 wind sweep, T-070 click anywhere (when its tiles exist), T-037 result line, T-035 wind, T-073 burn scar, T-059 command menu, T-061 first-run guide, T-031, T-030, then T-036 and T-088 if time allows |
| **pages** | Claude Code | T-065 cluster page, T-067 guide and method pages, T-075 operator console |
| **deploy** | Codex | T-014 deployment, T-056 runner at logon, T-047 homelab GPU worker, T-024 laptop GPU worker, T-023 uptime watch, T-069 tiles on every worker, T-087 judging-window readiness |
| **api** | Codex | T-064 cluster API, T-066 settlements, T-076 API page, T-074 accounts and roles, T-055 Dependabot, T-077 security, T-038 load and failover, T-078 testing record, T-016 final docs pass |
| **data** | Codex | T-068 Bulgaria-wide tiles, T-079 public-readiness check, then T-089 Android if time allows |

```
Maintainer   M-22 name, domain ─▶ M-23 nameservers ──┐      M-18 public ─▶ M-14 register (28 Nov)
             M-24 home server                        ▼             ▲
docs         T-062 backlog ─▶ T-063 Cloudflare ─────▶ public site  │  T-081, T-083, T-082 ─▶ T-084 package
deploy       T-014 ─▶ T-047 ─▶ T-024 ─▶ T-023 ──────────────▶ T-069 ─────────────▶ T-087
api          T-064 ─▶ T-066 ─▶ T-076 ─▶ T-074 ─▶ T-077 ─▶ T-038 ─▶ T-078
data         T-068 tiles ───────────────────────────▶ T-079 ─┘
map          T-053 ─▶ T-034 ─▶ T-071 ─▶ T-070 ─▶ T-037 ─▶ T-035 ─▶ T-073 ─▶ T-059
pages        T-065 ─▶ T-067 ─▶ T-075
```

**The pages lane does not collide with the map lane.** Each new page has its own route file, its
own locale namespace and its own stylesheet, and adds one line to the router. The map lane keeps
`App.tsx`, `src/map/` and the result panel.

**Merging.** Until 4 December an agent may merge on green checks and a review. From 16 November a
review that has not come from the other agent within 12 hours may come from a fresh, independent
Claude session instead (`agents/README.md`, "Merging until 4 December").

**Contract changes.** The maintainer approved ADR-0023 and ADR-0024 on 16 November, and delegated
the approval of later contract changes to the manager until the freeze. Each one still needs its
ADR, and the ADR records the delegation.

| Date | Milestone |
|------|-----------|
| 17 Nov | T-062: the review backlog is merged |
| 18 Nov | M-22: the name is decided and the domain registered. M-24: the home server is prepared. T-014: the site runs on the home server, reachable over the tailnet |
| 19 Nov | M-23: the nameservers point at Cloudflare. T-047: a run computed on the GTX 1660 |
| 20 Nov | T-063: the site is public on its domain. T-024: a run computed on the RTX 5050. T-064: the cluster API |
| 21 Nov | T-053: watch the fire grow. T-066: settlements. T-023: the uptime watch runs |
| 22 Nov | **Gate 1.** T-065: the cluster page. T-072: the Kresna fit. If the site is not public from home, a VM is rented the same day |
| 23 Nov | T-034, T-037. **Gate for T-068:** the tiles build, or the coverage falls back to five regions |
| 24 Nov | T-067, T-035, T-079. Host review: stay on the home server or move to a VM. **Gate for T-074:** in review, or cut |
| 25 Nov | **Gate 2.** T-071, T-073, T-069, T-077, T-038, T-081 draft. M-18: the repository is public. A High issue that is not in review today is cut |
| 26 Nov | T-070, T-075, T-059, T-082, T-083 draft, T-078 |
| 27 Nov | **Feature freeze** (M-15). T-061, T-031. T-084: the package. M-10: the Bulgarian texts are approved |
| 28 Nov | **M-14: register.** T-015, T-016 |
| 29 Nov | The registration closes. The site counts as judged from today |
| 30 Nov | T-085: the videos |
| 1 Dec | T-087: readiness proven. The schedule of defences is published |
| 2–3 Dec | T-086 mock sessions, M-11, M-12, M-25 |
| 4–6 Dec | The tournament |

**Cut order if time runs short:** the stretch items (T-088, T-089), then T-036, T-030, T-031 and
T-061, then the operator console (T-074, T-075), then the burn scar on the map (T-073), then
Bulgaria-wide coverage down to five regions. The public site, both GPU workers, the animation,
the cluster page, the wind sweep, the fire's path, the documentation per Appendix 1, the brochure
and the deck are never cut.

## Machines

| Machine | Role | State on 16 November |
|---------|------|----------------------|
| Homelab, GTX 1660 (`sm_75`), Ubuntu 24.04 | **Public site** (web, API, PostgreSQL, CPU worker, tunnel) and GPU worker | On for four days, and on the tailnet. The GPU is idle; 175 GB of disk and about 9 GB of memory are free. Nothing of WildfireBG runs there yet, and no tunnel connector. It has no backup power and does not update or restart itself. The maintainer allowed `sudo` on 16 November; agents do not hold the password, so M-24 has the one command they need run. About ten unrelated containers run there: leave them alone |
| Laptop, RTX 5050 (`sm_120`), Windows 11 | GPU worker, GPU CI runner, presentation, offline fallback | The CI runner `wildfirebg-rtx5050` is offline; it stops with every restart until T-056 is done. The maintainer allowed agents to start it and to set it to start at logon |
| VM | None, for now | Not rented (ADR-0022). The maintainer said on 16 November that its cost is not a problem. Rented on 22 November if the site is not public from home, or after the host review of 24 November |

A machine that is switched on is not yet a machine that works. The laptop GPU counts as available
for a merge only when the runner is online (`agents/shared/linear-workflow.md`, "Things an issue
may be waiting for").

## Risk register

| Risk | Likelihood | Impact | Response |
|------|-----------|--------|----------|
| Pull requests wait days for a review again | High | High | The 12-hour rule of 16 November. T-062 clears the backlog first. The daily status names every pull request older than 12 hours |
| The scope added on 16 November does not fit eleven days | High | High | Six lanes that share no file; two gates (22 and 25 November) and a cut order. The stretch items do not start before the High issues are in review |
| The home server, home power or home internet is down during judging | Medium | High | The uptime watch (T-023) measures it; the host is reviewed on 24 November and a VM takes the same files. The offline page (T-080) shows the project when the origin is down. M-24 makes the server start after a power cut. The laptop's local stack and the video are the fallbacks on the day |
| The name or the domain is late (M-22, M-23) | Medium | High | Due 18 and 19 November. A nameserver change can take a day. The stop-gap is a Tailscale Funnel address. The documentation file must carry the name, so a late name delays T-081 |
| The jury asks who wrote the code | High | High | The repository shows the agents. The documentation says it in one open sentence. The mock sessions (T-086) rehearse the answer. The checkbox of Appendix 4 is the maintainer's decision (M-25) |
| The accounts of T-074 add an attack surface to a server in a home | Medium | Medium | No sign-up, no personal data, accounts from the command line only, argon2id, strict cookies, CSRF protection, a lockout. Cut at its gate of 24 November if not in review |
| The Bulgaria-wide tiles do not build, or do not fit on every worker | Medium | Medium | Gate on 23 November; the fallback is five named regions. Kresna and the synthetic landscape are untouched |
| The self-hosted GPU runner on a public repository runs code from a fork | Low | High | T-079 proves that it cannot, before and after the repository opens |
| Another service on the home server fills the disk or the memory | Low | High | The stack has its own Compose project and volumes. The runbook's "The site is down" lists it as a cause |
| Claude Code usage limits stop a lane | Medium | Medium | Codex has three lanes and no usage limit. If a Claude lane stops, the docs lane has priority, then the map lane |
| A fitted Kresna result is read as validation | Medium | Medium | T-072 keeps it in a separate, dated part and says in plain words that it is fitting. The other agent reviews the wording |
| Minutes on the time slider claim more than the model knows | Medium | Medium | ADR-0023: always "≈", always next to the step, one sentence of basis |
| Laptop unavailable or unstable on judging day | Medium | High | The homelab serves the site and has its own GPU; the video covers a total failure (ADR-0022, section 5) |
| A landscape rebuilt on another platform fails its checksum | Medium | Medium | Workers verify checksums and skip a bad landscape (ADR-0019); copy the rasters from a host where they verify |
| The laptop CI runner is offline when an engine change is merged | Medium | Low | Check the runner list before such a merge; T-056 makes it start at logon |
| CUDA results diverge from CPU | Low | Medium | Equivalence tests and documented tolerance; CPU remains the reference |
| Agent output drifts from contracts | Medium | Medium | Contract tests; an ADR for every change; reviews |
| Land cover mapping to fuel classes is wrong | High | Medium | Documented as an assumption; sensitivity note in the report |
| Bulgarian texts drift from the fact-checked English report | Medium | Medium | English first, same pull request (ADR-0020); T-015 fact pass; M-10 approval |

## Decisions

All decisions are recorded as ADRs. The index is `docs/decisions/README.md`.

Decided on 10 November 2026: deployment topology (ADR-0018), run outputs in PostgreSQL and the
queue rules for remote workers (ADR-0019), Bulgarian deliverables (ADR-0020), the Kresna
comparison goes ahead (M-09), the animation goes ahead with date gates (M-16), a gated
simulation length control (T-048).

Decided on 12 November 2026: the public site runs on the home server behind a tunnel
(ADR-0022); agents may merge until 4 December; more of the work goes to Claude Code; the
interface gets a design system, a home page and an organised command menu; watching the fire
grow is in scope.

Decided on 16 November 2026 (the maintainer's answers; the list of what he delegated is in the
checkpoint):

- **Dates.** Feature freeze on 27 November, registration on 28 November. After the freeze only
  fixes.
- **The time slider shows approximate minutes** (ADR-0023, option B) and the arrival-time route
  is approved (ADR-0024). Later contract changes are approved by the manager until the freeze.
- **Reviews.** After 12 hours without a review from the other agent, a fresh independent Claude
  session may review.
- **Cloudflare.** Agents create the tunnel, the zone and the records through the connector and
  report each change. The domain is a `.app` name registered at Namecheap; only its nameservers
  point at Cloudflare. A rate rule, cookie-free statistics and an offline page are wanted.
- **The home server.** Agents may deploy and restart the WildfireBG project without asking, may
  use `sudo` (through the maintainer, M-24), and leave everything else on the machine alone.
- **The repository** becomes public before the registration and stays public until at least
  7 December. GPL-3.0 is final.
- **The interface** opens in Bulgarian by default and must work on phones.
- **Money** is not a limit for the domain, printing or a VM.
- **Not decided:** the project's name (M-22), and whether the operator role goes ahead (T-074:
  proposed, the maintainer may cancel it).

## Open items for the maintainer

In order, on 16 November. Each has a Linear issue with the steps.

1. **Start the sessions.** One per lane; the prompts are in `agents/prompts/`. Today: the docs
   lane (T-062, the backlog), the api lane (T-064) and the data lane (T-068). The deploy, map and
   pages lanes start when the backlog is merged.
2. **M-22, by 18 November:** decide the name and register the `.app` domain at Namecheap. Name
   ideas are in the comment on the issue.
3. **M-24, by 18 November:** one command on the home server, and one BIOS setting.
4. **M-23, by 19 November:** set two nameservers at Namecheap.
5. **T-074:** say "no" on the issue if you do not want an operator login. Silence means it goes
   ahead.
6. **M-25:** the consent declaration to the school by 27 November; the town of the school, the
   mentor's position, and the phone numbers and e-mail addresses for the documentation.
7. **M-26, by 24 November:** half an hour for the restart test and the hotspot test.
8. **M-18, 25 November:** make the repository public after the GO of T-079.
9. **M-10, 25 to 27 November:** read and approve the documentation, the brochure and the deck.
10. **M-15, 27 November:** the freeze review.
11. **M-14, 28 November:** register on the host school's site with the text of T-084.
12. **From 30 November:** M-11 (videos), M-12 (edit the deck, mock sessions), M-25 (the folder).
