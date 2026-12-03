# Tournament readiness: scoring criteria and evidence

For the maintainer and for the defence. State of the repository on 2 December 2026, read from `main`.
Each row names the evidence (a file in the repository or a URL) and, in plain words, what is missing or
weak. The scoring is the one in the regulations: general characteristics 20, design 25, implementation
35, presentation and defence 20 (total 100). "Gap" is deliberately blunt: it is what a juror could point
at, not what we hope they miss.

Public site: <https://homelab.tail2580a5.ts.net> (Tailscale Funnel, home server, no domain). Code:
<https://github.com/velislav088/WildfireBG> (GPL-3.0-or-later).

## General characteristics (20)

| Criterion | Evidence | Gap |
|---|---|---|
| Originality | A probabilistic burn map from an ensemble run on a GPU, with a CPU reference and a bit-identical equivalence test ([`docs/report/report.md`](../report/report.md) sections 2 and 4, [`docs/model/benchmarks.md`](../model/benchmarks.md)); a live cluster page that shows which machine computed a run (`/cluster`, [ADR-0025](../decisions/ADR-0025-public-cluster-telemetry.md)). | Wildfire spread models are not new, and ours is a simple cellular automaton. The originality is in the engineering (equivalence, repeatability, distributed queue), and the report says so. Do not claim a new fire model. |
| Completeness | The whole path works end to end: map, wind, queue, three workers, result, time slider, history, bilingual interface, deployment, backups ([`deploy/README.md`](../../deploy/README.md), [`docs/runbook.md`](../runbook.md)). | One real landscape (Kresna Gorge) plus a synthetic one; Bulgaria-wide coverage was deferred. No accounts and no roles (see test accounts below). |
| Applicability | Educational decision-support aid, stated plainly ([`docs/report/report.md`](../report/report.md) section 1). The public site is up and the REST API is documented ([`docs/api.md`](../api.md), [`docs/api-guide.md`](../api-guide.md)). | The model is **not validated**: the comparison with the 2017 Kresna fire is poor (Jaccard 0.00 and 0.11, [`docs/model/validation.md`](../model/validation.md)). No real users; nothing is claimed beyond "could be used to teach". |

## Design (25)

| Criterion | Evidence | Gap |
|---|---|---|
| Technologies | C++17 and CUDA, Python and FastAPI, PostgreSQL 16 as the queue, React and Leaflet, Docker Compose, Caddy, Tailscale Funnel; each choice has a record ([`docs/decisions/`](../decisions/), 25 records; [ADR-0003](../decisions/ADR-0003-technology-stack.md), [ADR-0009](../decisions/ADR-0009-postgres-job-queue.md)). | The queue is a table, not a broker; load behaviour was not measured. A multi-threaded CPU engine was not built, so the GPU speed-up is against one thread. |
| Architecture | Three modules joined by documented contracts ([`docs/architecture.md`](../architecture.md), [`docs/engine-interface.md`](../engine-interface.md), [`docs/api.md`](../api.md)); workers on three machines claim runs with `SKIP LOCKED` and a lock deadline; the real state is visible at `/v1/workers` and `/cluster`. | Failover is covered by automated queue tests but its timing is measured on the real stack: 4 of 4 takeovers in about 52 s on 3 December, 2 of 4 before the fix on 2 December ([`docs/benchmarks/failover.md`](../benchmarks/failover.md); no claim of ten successful takeovers). Single point of failure: one home server with no backup power ([ADR-0022](../decisions/ADR-0022-homelab-host-and-tunnel.md)). |
| UI and UX | Home, map and cluster pages; wind compass; Bulgarian and English; keyboard and phone use; light and dark themes; axe checks in 10 browser tests ([`web/`](../../web/), [`web/DESIGN.md`](../../web/DESIGN.md), screenshots in [`docs/demo/screenshots/`](../demo/screenshots/)). | No usability test with people outside the team is recorded. The first-screen JavaScript budget is 125 KiB gzip, raised from 120 for the wind compass (`web/scripts/check-budget.mjs`). Map tiles and the "current wind" button need internet access. |

## Implementation (35)

| Criterion | Evidence | Gap |
|---|---|---|
| Code quality | Contracts, typed API models, SPDX headers on every source file, linters and type checks in CI ([`.github/workflows/ci.yml`](../../.github/workflows/ci.yml)), module READMEs. | No code coverage figure (never measured). |
| Speed | RTX 5050 9.8 to 13.4 times faster than one CPU thread; GTX 1660 17.2 to 19.9 times against a slower CPU ([`docs/model/benchmarks.md`](../model/benchmarks.md)); a Kresna run takes about 2 s on the GPU and 5 s on the CPU ([`docs/testing.md`](../testing.md)). | In the app the user sees a smaller gain (4.4 s against 8.5 s, [`docs/demo/README.md`](../demo/README.md)). No load test with many users. |
| Easy installation | One command: `docker compose -f deploy/docker-compose.yml up -d --build` ([`README.md`](../../README.md)); the CI job "Deployment" builds the images and starts a real CPU stack. Native launcher `scripts/dev/demo.ps1` and `demo.sh`. | The CUDA build and the Kresna tile are a longer manual route ([`docs/runbook.md`](../runbook.md)). Docker Compose v2.24+ is required. |
| Stability and security | Typed validation, body, ensemble and grid caps, 30 runs per client per hour (`429`), trusted proxy hops only, fixed file names, parameterised SQL, engine in a separate process with a time limit ([`api/wildfirebg_api/limits.py`](../../api/wildfirebg_api/limits.py), [`SECURITY.md`](../../SECURITY.md)); security headers, request and queue limits and unprivileged containers ([`docs/security.md`](../security.md)); smoke script and a 30-minute uptime workflow ([`scripts/smoke.py`](../../scripts/smoke.py), [`.github/workflows/uptime.yml`](../../.github/workflows/uptime.yml)). | The security audit of 3 December ([`docs/security.md`](../security.md)) lists the defences, their tests and the known gaps; there is no external penetration test. The uptime watch does nothing until the repository variable `PUBLIC_BASE_URL` is set. No rate-limit or reboot test on the real public host is recorded in the repository. |
| Error handling | Coded API errors ([`docs/api.md`](../api.md)); translated messages in the interface; failed refreshes on the cluster page keep the last data and say so; an ignition outside the landscape is rejected before queueing; tests in `api/tests/` and `web/e2e/`. | Behaviour when the public host loses power is described in the operations guide, not demonstrated on the real host. |
| Version control | Pull request for every change, Conventional Commits checked in CI, CODEOWNERS, release notes by `cliff.toml`, 25 decision records, a checkpoint per session ([`checkpoints/`](../../checkpoints/), [`CONTRIBUTING.md`](../../CONTRIBUTING.md)). | The project is developed under one account with AI coding agents under the author's direction. Report section 8, "Roles", says so; the author must be ready to explain it (question 42 of [`docs/presentation/qa.bg.md`](../presentation/qa.bg.md)). |
| Automatic testing | 599 test definitions: 76 engine, 155 API, 152 web, 58 browser, 27 deployment, 131 scripts ([`docs/testing.md`](../testing.md), generated and checked for freshness in CI); six CI jobs and a GPU job on a self-hosted runner. | The numbers are definitions, not pass counts: parametrised tests run as more cases. The GPU job runs only on the laptop and only when it is online. No coverage figure. |
| UI quality | See "UI and UX". Playwright flows in two languages and themes, axe accessibility checks. | The browser tests use a mocked API; the real stack is checked only by the smoke script. |

## Presentation and defence (20)

| Criterion | Evidence | Gap |
|---|---|---|
| Evidence from testing and validation | [`docs/testing.md`](../testing.md), [`docs/model/benchmarks.md`](../model/benchmarks.md) (15 of 15 equal runs on two GPUs, a deliberate 5 % error is caught), [`docs/model/validation.md`](../model/validation.md) (the poor comparison, shown as it came out). | The strongest evidence is for the engine (equivalence, speed), not for the model. Failover time and load were measured in a short series ([`docs/benchmarks/failover.md`](../benchmarks/failover.md)); the series is small. Stated openly in [`docs/presentation/numbers.bg.md`](../presentation/numbers.bg.md). |
| User documentation | [`README.md`](../../README.md), [`docs/demo.md`](../demo.md) (scenarios), [`docs/api-guide.md`](../api-guide.md), [`docs/runbook.md`](../runbook.md), module READMEs. | There is no short user guide for a person who has never seen the app (what the probability means, how to read the map), apart from the interface text and the home page. The documents are mostly English; the Bulgarian ones are the report, the brochure and the talk materials. |
| Documentation per Appendix 1 | [`docs/report/bg/report.md`](../report/bg/report.md): headings 1 ТЕМА, 2 АВТОРИ, 3 РЪКОВОДИТЕЛ, 4 РЕЗЮМЕ with 4.1 to 4.7 exactly as in the regulations; A4, Times New Roman 12 pt, line spacing 1.5; **5 pages** when built on 2 December 2026 with Times New Roman and the real contacts; three figures from the interface. Built by `node scripts/docs/build_pdf.mjs report` (fails above 5 pages or with another font). | Phone numbers and e-mail addresses are placeholders in the repository by design and are filled from an untracked file at build time. The page budget is tight: about two lines are left on page 5, so any addition needs a cut. Figure 3 shows the laptop worker offline at the moment of the screenshot; retake it if the laptop is on. The file for the folder must be built on the maintainer's machine (Times New Roman), not taken from CI (Liberation Serif). |
| Advertising materials | Two-sided brochure ([`docs/brochure/brochure.html`](../brochure/brochure.html), 2 pages, built by `node scripts/docs/build_pdf.mjs brochure`); three scripted demo videos of 3, 5 and 10 minutes ([`docs/presentation/demo-videos.md`](../presentation/demo-videos.md), recorded locally, not in git). | The brochure QR code points to the repository, not to the live site (the site address is printed as text). The regulations ask for one advertising brochure; our format (one A4 sheet, two sides) is a default, not confirmed. The preview PNGs in `docs/brochure/` are older than the last text change. The videos are not versioned; they must be in the Drive folder and on the stick. |
| Presentation | Motion deck, one offline HTML file, plus PDF and editable `.pptx` ([`docs/presentation/README.md`](../presentation/README.md), [`docs/presentation/outline.md`](../presentation/outline.md)); numbers checked against the report by `scripts/docs/deck_facts.py`. | The deck's distributed-system animation shows two workers as an illustration; the real site has three. The deck's rehearsal checklist (projector, two rehearsals) is not ticked in the README. |
| Defence | Speaker script with a clock ([`docs/presentation/speaker-script.bg.md`](../presentation/speaker-script.bg.md), 9 min 15 s), 48 questions and answers in Bulgarian ([`docs/presentation/qa.bg.md`](../presentation/qa.bg.md)), a one-page number sheet, a real-versus-simplified page. | The two timed mock sessions in [`docs/presentation/mock-sessions.md`](../presentation/mock-sessions.md) are not recorded as done. The 15 minutes include questions. The author must be able to explain the role of the coding agents in his own words, and the weak validation without defending it. |

## Other requirements of the regulations

| Item | Evidence | Gap |
|---|---|---|
| Test accounts for all main roles (category text) | None: the app is public and anonymous, so it has no roles ([`docs/presentation/qa.bg.md`](../presentation/qa.bg.md), question 40). | A juror reading the category text literally may mark this down. An operator role was considered and left out (deferred). |
| Folder: flash drive, documentation, brochure, Appendix 4 declaration | Package recipe in the maintainer's submission notes; the documentation and brochure build from this repository. | The signed Appendix 4 declaration and the school consent declaration are the maintainer's paper tasks, outside the repository. |
| Personal data | No phone numbers or e-mail addresses in git (placeholders only). | Names of the author, school, class and mentor are committed in the Bulgarian report, as the regulations require them in the documentation. |

## Placeholders the maintainer must fill

In `docs/report/bg/contacts.local.json` (untracked; shape in `contacts.example.json`), before building the
file for the folder: `author_phone`, `author_email`, `mentor_phone`, `mentor_email`. The mentor's position
("старши учител по информатика и информационни технологии") and the school town (Велико Търново) were
given by the maintainer; confirm them before printing.
