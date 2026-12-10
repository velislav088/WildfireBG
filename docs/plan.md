# Project plan: WildfireBG

Single source of truth for scope and schedule. Decisions are in `docs/decisions/`. Progress is in
`checkpoints/`. Tasks and dates are in Linear (project "WildfireBG: national olympiad").

Last revised: 11 December 2026. The project has moved from the November tournament to the
national olympiad НОИТ 2026/27. The maintainer approved the phases below on 9 December
(`checkpoints/2026-12-09-claude-olympiad-plan.md`). The tournament plan is kept as a record at the
end of this page.

## Goal

A browser tool where you click a point in Bulgaria, set the wind, and see where a fire is likely
to spread, how soon, which settlements and protected areas are in its path, and who should be
warned. It runs thousands of randomized simulations on GPUs in more than one machine. It is in
Bulgarian and English, has no login, and complements EFFIS and the national systems; it does not
replace them.

The question the olympiad version answers: where will this fire be in a few hours, who should be
warned, and which protected areas are at risk. Anything that does not serve it is cut or left as
a stretch goal.

## The olympiad

Facts from the НОИТ 2026/27 regulations (read on 9 December 2026).

| Date | What |
|------|------|
| by 12 Dec 2026 | The idea is registered (done on 9 December). The category is "Съвременни системи за визуална информация". Everything in the registration, the name included, can be edited later |
| 13–21 Dec | School round: the school commission checks the idea |
| 9 Jan 2027 | List of projects admitted to the regional round |
| by 25 Feb | Paper documents to the school commission |
| by 1 Mar | Upload: source, executables, documentation (Appendix 1), presentation, archive in the required structure, and the AI-use declaration (Appendix 5). We upload by 27 Feb |
| by 6 Mar | Regional round: public defence |
| 17 Apr | List of national finalists |
| 8 May | National round |
| 11 May | Results |

- **Grade:** 50 % a one-hour test, 50 % the project. The defence is 20 minutes including
  questions.
- **Scoring of the project:** general characteristics 20, design 25, implementation 35,
  presentation and defence 20 (the tournament had the same split).
- **Online window:** the site must be online from a week before the regional round to a month
  after the final, with test accounts for every role if the app has roles. It has none.
- **AI-use declaration (Appendix 5):** false or incomplete information means disqualification.
  WIL-146 collects the evidence.
- **Licence:** GPL-3.0.

## Phases

The phases and their gates are Linear milestones. The scope proposal of 10 December (a Linear
document in the project) has the reasoning. Each phase is a gate for the next: real time before
the warning area, content before the 3D view.

| Phase | Dates | Goal | Exit criterion |
|-------|-------|------|----------------|
| **Week 1** | 9–11 Dec | Scope review and registration | Regulations read; scope reviewed against existing solutions; repository and Linear cleaned up; registration text ready by 11 Dec |
| **A: make it true** | 22 Dec – 10 Jan | Real time per step, wind that changes over time, the Кресна 2017 back-test v2 | Steps are shown as real minutes and hours (WIL-154); the engine takes an hourly wind series (WIL-155, ADR-0029); the back-test is re-run with fire detections for ignition and timing and reanalysis wind, and v1 is kept beside it (WIL-156). **Gate on 10 Jan:** if these are not done, the optional second fire (WIL-157) moves out and Phase B is re-sized |
| **B: make it useful** | 11–31 Jan | Anywhere in Bulgaria, warning area with a CAP export, Natura 2000 sites, fires that start on farmland | A run can start anywhere in Bulgaria, with high-risk areas pre-built (WIL-158); the result lists the settlements reached within N hours, a draft warning text and a CAP file (WIL-159); threatened protected areas are listed (WIL-160); farmland presets (WIL-161). **Gate on 31 Jan:** an `Optional` issue that is not in review is cut |
| **C: make it shine** | 1–20 Feb | 3D time-lapse, commission mode, stable hosting | The fire grows over 3D relief with arrival-time contours (WIL-162); the site opens on a scenario that plays in seconds with every GPU off (WIL-163); a mobile pass (WIL-164, optional); the address and monitoring are stable from 15 Feb (WIL-148). **Feature freeze: 20 Feb** |
| **D: submit** | 20 Feb – 6 Mar | Documentation, presentation, archive, defence | Paper documents by 25 Feb; archive uploaded by 27 Feb (WIL-165, WIL-166); AI-use declaration complete (WIL-146); regional defence by 6 Mar |

After the freeze only fixes are merged. Anything not done is named as future work. New ideas go on
Linear as Backlog and wait for the next planning review. The pace is reported in a project status
update every Sunday.

**Not in scope:** sending real BG-ALERT messages, crown fire, spotting, fuel moisture maps, AI or
ML inside the model, login and user accounts. A detection ingest API and a damage report are
stretch goals.

**Decisions so far:** the real-time and wind-series contract is ADR-0029 (accepted on
10 December, amended twice on 11 December). The index is `docs/decisions/README.md`. Contract
changes need an ADR that the maintainer accepts.

## Where tasks live, and how work is done

- **Tasks, order, owners, estimates and due dates** are in Linear: team WIL, project "WildfireBG:
  national olympiad". Briefs for agents are in `agents/tasks/`; the process is in
  `agents/shared/linear-workflow.md`.
- **Roles:** see `agents/README.md`, "Roles from 9 December 2026".
- **Merging:** see `agents/README.md`, "Merging from 9 December 2026".
- **Reviews of numbers:** model calibration and validation results are checked independently
  before they are published.
- **Privacy:** no personal data in the repository, Linear or GitHub comments (WIL-149).

## Machines

State from `docs/runbook.md` and `docs/deployment-operations.md`. A machine that is switched on is
not yet a machine that works; check before you rely on it
(`agents/shared/linear-workflow.md`, "Things an issue may be waiting for").

| Machine | Role | Notes |
|---------|------|-------|
| Homelab, GTX 1660 (`sm_75`), Ubuntu | **Public site** (web, API, PostgreSQL, CPU worker) behind a Tailscale Funnel address, and a GPU worker (systemd user service). Daily database backup at 03:15 | No backup power; the maintainer enables Docker and Tailscale at boot (M-24, WIL-133, still open). Other services run there: leave them alone (ADR-0022) |
| Laptop, RTX 5050 (`sm_120`), Windows 11 | GPU worker, GPU CI runner, defence machine, offline fallback. Pulls the database backups | The CI runner starts at logon (WIL-95, done). The GPU is off on battery |
| VM | None | Not rented. The stable address and the fallback if the homelab is down are WIL-148 |

The name and the domain are not final (WIL-144, WIL-148). Until then the site is on the Tailscale
Funnel address.

## Risk register

| Risk | Likelihood | Impact | Response |
|------|-----------|--------|----------|
| The Кресна back-test v2 stays poor | Medium | High | Publish it anyway, beside v1. The wording about "in a few hours" stays cautious. An honest negative result is the story |
| The AI-use declaration (Appendix 5) is incomplete or wrong, and the project is disqualified | Low | High | WIL-146 collects the evidence from the repository and Linear. The maintainer reviews every line before he signs |
| Real time (A1) changes the engine contract and breaks workers or old results | Medium | High | ADR-0029; runs are fenced to their model version; the CPU engine stays the reference; tests before merge |
| Phase A slips and the later phases lose time | Medium | High | Gates on 10 and 31 Jan; `Optional` issues are cut first; the weekly pace review |
| The maintainer understands too little of the code to defend it | Medium | High | Each merged feature gets a short "how it works" note. Defence practice from February. The test is half of the grade: WIL-147 |
| The site is down while the commission judges | Medium | High | Commission mode (WIL-163) works with every GPU off; the uptime watch (WIL-48); a static fallback and a stable address from 15 Feb (WIL-148); the laptop's local stack and a video on the day |
| The homelab has a power cut, a full disk or a reboot without Docker | Medium | High | M-24 (WIL-133) and the restart test (WIL-135); daily backups copied to the laptop; the runbook's "The site is down" |
| Data for "anywhere in Bulgaria" is too big, or the tiles fail their checksum | Medium | Medium | Pre-build the high-risk areas; cache on demand; workers verify checksums (ADR-0019); fall back to named regions |
| BGAlert or РИОСВ do not answer | High | Low | The CAP export is a standard output and works without them (WIL-145 is the contact) |
| A fitted result is read as validation | Medium | Medium | Fitting and validation stay in separate, dated parts, in plain words |
| Minutes on the time slider claim more than the model knows | Medium | Medium | ADR-0023 and ADR-0029: always "about", next to the step, one sentence of basis |
| Bulgarian texts drift from the English ones | Medium | Medium | English first, same pull request (ADR-0020); a fact pass before the upload |
| The self-hosted GPU runner runs code from a fork of a public repository | Low | High | T-079 (WIL-118, still open) proves that it cannot; check again whenever CI changes |
| Usage limits of the agents stop work in a busy week | Medium | Medium | Keep issues small, with exit criteria in Linear, so another session can take over |
| Personal data reaches the public repository | Low | High | The privacy check in CI (WIL-149) and the rule in `agents/README.md` |

## Open items for the maintainer

Checked against Linear on 11 December 2026. Each has an issue with the steps.

1. **WIL-144, name:** keep WildfireBG or change it. The registration can be edited later, so the
   name is not fixed by it.
2. **WIL-152, school round (13–21 Dec):** the printout and the consent declaration.
3. **WIL-145:** contact BGAlert and РИОСВ. Claude drafts; the maintainer sends or visits.
4. **WIL-133 (M-24):** one command on the home server and one BIOS setting.
5. **WIL-135 (M-26):** half an hour for the restart test and the hotspot test.
6. **WIL-147:** prepare for the test (half of the grade).
7. **WIL-146:** review and sign the AI-use declaration (Appendix 5).
8. **WIL-166:** upload the archive by 27 February and defend at the regional round.

Done: the regulations and registration (WIL-138), the scope approval (WIL-150), the two data
accounts for reanalysis wind and fire detections (WIL-151).

## The tournament (8 November to 4 December 2026), kept as a record

The plan for the "Джон Атанасов" autumn tournament, category 3 "Разпределени приложения".
The project scored 83 of 100 points, with no failures during the defence. The older revisions are
in `checkpoints/2026-11-10-claude-planning.md`, `checkpoints/2026-11-12-claude-planning.md`
(and `-2`, `-3`) and `checkpoints/2026-11-16-claude-planning.md`. Linear keeps the tasks in the
project "WildfireBG: tournament build".

**What drove it.** Registration closed on 29 November (we registered on 28 November) with a link
to all material; source code was a condition for admission. The site had to be reachable from
then on. The defence was 15 minutes including questions. The documentation followed Appendix 1,
and the paper folder held a flash drive, the documentation, a brochure and the signed declaration
of Appendix 4. The scoring was 100 points: general 20, design 25, implementation 35,
presentation and defence 20. The feature freeze was on 27 November.

**What was built.** A CPU reference engine and a CUDA engine that match within tolerance; a job
API and queue with workers on more than one machine (ADR-0018, ADR-0019); a web map with
click-to-ignite, wind controls, a simulation length control and a probability overlay in English
and Bulgarian; a time slider with approximate minutes (ADR-0023, ADR-0024); a public cluster page
(ADR-0025); guide and method pages; the Kresna Gorge tile and an honest comparison with the fire
of August 2017; a public site on the home server behind a tunnel (ADR-0022); a security record,
a testing record and the documentation, brochure, deck and package in Bulgarian.

**How it was run.** Six lanes of work, one session per lane, with Claude Code and Codex as
separate agents and two gates before the freeze. `agents/README.md` keeps this setup in "The
tournament setup (8 November – 4 December 2026), kept as a record". It has been replaced by the
roles of 9 December.

**What carried over.** The gaps the judges named and the maintainer's wish for more substance led
to the olympiad scope: real time, changing wind, a better back-test, coverage of Bulgaria, a
warning area, protected areas and an easy way for a commission to judge it. Work that was not
finished for the tournament (the wind sweep, the burn scar, the command menu, the first-run
guide, scenario comparison and the downloads) is in Linear as `Deferred` or `Optional`.

**Lessons for planning.** Everything a juror sees must be done well before the registration
date. Name the gates and the cut order in advance. The review queue was the main risk, so the
merge rule must not depend on one slow reviewer. The home server needed a power-cut recovery
and a backup from the start.
