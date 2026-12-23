# Agents: how AI coding agents work in this repository

Two agents work on this project: **Claude Code**, which drives, and **OpenAI Codex**, which
reviews (see "Roles from 9 December 2026"). The maintainer (`velislav088`) decides scope and
approves contract changes.

## Operating model

1. Work is split into **tasks**. Tasks, order, owners, blockers and due dates live in Linear
   (team WIL, project "WildfireBG: national olympiad"; the tournament's project is "WildfireBG:
   tournament build"); see `shared/linear-workflow.md`. Each task
   has one owner agent, a scope, and acceptance criteria, with a brief in `agents/tasks/active/`.
2. An agent starts a session by reading, in this order: the latest checkpoint, this
   file, `agents/shared/`, its role and workflow, and its task brief.
3. The agent works on a branch, opens a PR, and ends the session with a checkpoint.
4. The other agent (or the maintainer) reviews. Claude Code may merge under the rule below
   ("Merging from 9 December 2026"). Outside that rule, only the maintainer merges.

Nothing is handed over through chat. If it is not in the repository, it does not exist for
the next session.

## Folder map

| Path | Purpose |
|------|---------|
| `shared/project-context.md` | What the project is, its scope and non-goals |
| `shared/conventions.md` | Code, commit, branch and documentation rules |
| `shared/definition-of-done.md` | When a task counts as finished |
| `shared/linear-workflow.md` | How to pick, track and close work in Linear |
| `shared/glossary.md` | Fire and project terms, used consistently |
| `shared/do-not-touch.md` | Locked decisions and paths |
| `claude/role.md`, `claude/workflow.md` | Claude Code: what it owns and how it works |
| `codex/role.md`, `codex/workflow.md` | Codex: what it owns and how it works |
| `tasks/TEMPLATE.md` | Format for a task brief |
| `tasks/active/` | Open tasks |
| `tasks/done/` | Closed tasks, kept for the record |

## Roles from 9 December 2026

Decided by the maintainer on WIL-141 (9 December 2026). This section replaces the lanes, the
ownership table and the merge rule of the tournament; they are kept below as a record.

- **One driver.** Claude Code is the project manager and the default implementer in every area:
  `sim/`, `config/`, `scripts/`, `api/`, `web/`, `deploy/`, CI and the documents. The maintainer
  renewed the manager role on 9 December with no end date: Claude Code plans, assigns, orders and
  records decisions on Linear, and comes back to him only for what only he can do (accounts,
  payments, the domain, contacts, registration, approving Bulgarian texts and contracts).
- **Codex is a tool of the driver's session**, run through the Codex CLI:
  - it reviews **every** pull request (`codex exec --sandbox read-only`, output kept with `-o`,
    and a summary of the findings and answers posted on the pull request);
  - it takes bounded implementation tasks that the driver hands over (tests, CI, deployment
    scripts, refactors with a clear spec), in its own worktree with `--sandbox workspace-write`.
    It never pushes; Claude Code reviews its diff before it goes into a pull request;
  - it checks the method and the numbers of model calibration and validation work independently
    before results are published.
  An agent never reviews its own work: when Codex implemented, Claude Code reviews.
- **Interactive Codex sessions are optional.** The maintainer may start one for a single issue.
  It works in its own worktree, its pull request is reviewed by Claude Code, and the parallel
  rules below apply.
- **Lane labels** in Linear (`docs lane`, `map lane`, …) are no longer sessions; they only sort
  issues by area. The agent labels `Claude`, `Codex` and `Maintainer` still say who does an issue.
- **Linear project:** "WildfireBG: national olympiad", with milestones Phase A to Phase D. Every
  issue has an estimate in points; the pace is reported in a project status update every Sunday,
  and issues labelled `Optional` are cut first when a gate is at risk.
- **Personal data** never goes into the repository, Linear or GitHub comments (WIL-149; see
  "Rules that apply to every agent").

### Parallel sessions (`wf-sync`), only when two sessions run at once

The sync folder `wf-sync`, beside the repository clones on the maintainer's laptop (outside every
repository, never committed),
with its status files, locks (`e2e`, `api-venv`, `runner`, `gpu`, `homelab`) and handoff lines is
used **only when an interactive Codex session runs at the same time as a Claude Code session**.
A Codex run started from the driver's session does not use it. When it is in use, each session
checks the other's status file before taking a lock-protected resource and at least every 45
minutes; the durable record is still the pull request and Linear comments.

### Model routing

From the maintainer's table of 2 December 2026; Opus and Sonnet moved to 5.6 on 24 December 2026.
The driver picks the model for each subagent or Codex run; a task between two rows says which row
it used.

| Task | Model and effort |
|------|------------------|
| Plan a feature | Opus 5.6, high |
| Build a feature | Sonnet 5.6, medium |
| Frontend UI | Opus 5.6, medium |
| Auth and payments | Opus 5.6, xhigh |
| Search the codebase | Haiku 5.5 or GPT-6 Luna, low |
| Renames and boilerplate | Haiku 5.5 or GPT-6 Luna, low |
| Write tests | Sonnet 5.6 or GPT-6.2 Sol, low |
| Nasty bug | Opus 5.6, xhigh, only when really stuck |
| Security audit | Opus 5.6, xhigh |
| Code review | GPT-6.2 Sol, xhigh (the Codex CLI) |

### Merging from 9 December 2026

The rule of 12 November, renewed by the maintainer on 9 December ("we keep the same rules"),
with no end date. Claude Code may merge a pull request when **all** of these hold:

1. Every check is green on the latest commit.
2. Codex has reviewed it (or Claude Code, if Codex wrote it), and every finding is fixed or
   answered on the pull request. If no review from the other agent arrives within 12 hours, a
   fresh, independent Claude session that is given only the pull request may review instead.
3. It does not change a contract (`docs/engine-interface.md`, `docs/api.md`, the schema of
   `config/spread_model.yaml`) beyond the exact text of an ADR **accepted by the maintainer**.
4. If it changes `sim/`, `config/` or `scripts/data/`, the laptop GPU runner is online first.

Documentation-only pull requests (no file under `sim/`, `api/`, `web/`, `deploy/`, `scripts/`,
`config/` or `.github/`) need green checks only. Squash merge; restore the Linear states the merge
changed; say on the pull request who reviewed. **Feature freeze: 20 February 2027**; after it
only fixes are merged. The maintainer may merge or stop anything at any time.

## The tournament setup (8 November – 4 December 2026), kept as a record

### Ownership at a glance

`web/` moved from Codex to Claude Code on 9 November 2026.

| Area | Owner | Reviewer |
|------|-------|----------|
| `sim/`, `config/`, `docs/model/`, `scripts/data/` | Claude Code | Codex |
| `web/` app: UI, design, translations, unit tests, Playwright flows | Claude Code | Codex |
| `docs/report/` (English and Bulgarian), `docs/brochure/`, `docs/presentation/`, `scripts/docs/` | Claude Code | Maintainer |
| `api/`, CI (`.github/workflows/`, `scripts/` checks, `scripts/ci/`), `deploy/`, `scripts/dev/`, `scripts/smoke.py`, e2e infrastructure (`web/playwright.config.ts`, `web/e2e/mockApi.ts`) | Codex | Claude Code |
| `docs/runbook.md`, `docs/deploy-handoff.md` | Codex | Claude Code |
| `docs/` (general), `agents/`, `.github/` (other than workflows) | Either, via PR | Maintainer |
| `docs/engine-interface.md`, `docs/api.md`, `docs/decisions/` | Proposed by owner | Maintainer approves |

### Lanes and assignment from 16 November 2026

On 16 November the maintainer answered the planning questions and supplied the regulations
(`checkpoints/2026-11-16-claude-planning.md`). The registration closes on 29 November, the feature
freeze is 27 November, and the scope grew (`docs/plan.md`, "Added on 16 November"). The work is
therefore split into six **lanes**. The ownership table above stays as it is for review and for
everything not listed here.

A lane is one chain of work for one session at a time. Every open issue has a lane label in
Linear. The maintainer starts a session for a lane, and the session takes that lane's next issue.
The lanes share no source file, so all six can run at once. Older files use "lane" for an agent's
whole ownership; a lane label is narrower.

| Lane label | Agent | Issues, in order | Reviews it |
|------------|-------|------------------|------------|
| `docs lane` | Claude Code | T-062 (review backlog), T-063 (Cloudflare), T-072, T-022, T-026, T-080, T-081, T-083, T-082, T-084, T-015, T-085, T-086 | Codex; the maintainer for the Bulgarian texts |
| `map lane` | Claude Code | T-053, T-034, T-071, T-070 (when its tiles exist), T-037, T-035, T-073, T-059, T-061, T-031, T-030, then T-036 and T-088 if time allows | Codex |
| `pages lane` | Claude Code | T-065, T-067, T-075 | Codex |
| `deploy lane` | Codex | T-014, T-056, T-047, T-024, T-023, T-069, T-087 | Claude Code |
| `api lane` | Codex | T-064, T-066, T-076, T-074, T-055, T-077, T-038, T-078, T-016 | Claude Code |
| `data lane` | Codex | T-068, T-079, then T-089 if time allows | Claude Code |

- The Linear label `Claude` or `Codex` says who does an issue. The lane label says which session.
  Linear's priority and due date give the order inside a lane; the table above is the same order.
- **Takeovers.** `api/` is Codex's again: the takeover of 12 November ends when T-046 and T-052
  merge. T-066 and T-068 touch `scripts/data/`, which is Claude Code's: Codex writes them and
  Claude Code reviews. T-063 and T-080 use the Cloudflare connector, which only Claude Code's
  sessions have: Claude Code does them and Codex reviews what lands in `deploy/`. Each such pull
  request says "lane takeover" and names its reviewer.
- **The pages lane and the map lane do not collide.** A new page has its own route file, its own
  locale namespace file and its own stylesheet, and adds one line to the router. The map lane
  keeps `App.tsx`, `src/map/`, the result panel, `styles.css` and the `common` locale files.
- Every `web/` task starts by invoking the `frontend-design` skill and uses only the tokens of
  `web/DESIGN.md`. The interface opens in Bulgarian by default and must work on a phone.
- **Review at the start of a session.** Before its own issue, a session reviews the open pull
  requests it is the reviewer for. Then the 12-hour rule below rarely has to be used.
- **Contract changes.** Each needs a short ADR. Until the freeze the manager (a planning session of
  Claude Code) accepts it under the maintainer's delegation of 16 November, and the ADR says so.
- **Gates.** 22 November: the site is public, or a VM is rented. 23 November: the Bulgaria-wide
  tiles build, or T-068 falls back to five regions. 24 November: T-074 is in review, or the
  operator console is cut. 25 November: a High issue that is not in review is cut. The stretch
  issues (T-088, T-089) start only when every High issue of their lane is in review.
- The project's name and its domain are not decided (M-22). Write no domain name into the
  repository, and keep the product name in one place in `web/`.
- The public site runs on the homelab, not on a VM (ADR-0022). Agents may deploy and restart the
  WildfireBG Compose project there without asking. They leave the other containers on that machine
  alone. The maintainer allowed `sudo` on 16 November, but agents do not hold his password: a step
  that needs it is written out for him in a maintainer issue (M-24 is the first).
- Phone numbers and e-mail addresses never go into the repository. It becomes public on
  25 November (M-18).

### Merging until 4 December

Decided by the maintainer on 12 November 2026, for the time until the submission on 4 December.
An agent may merge a pull request when **all** of these hold:

1. Every check is green on the latest commit.
2. The other agent has reviewed it on the pull request, and every finding is fixed or answered.
   An agent never counts its own review. **From 16 November:** if the other agent has not
   reviewed within 12 hours of the pull request being opened or of the last fix being pushed, a
   fresh, independent Claude session may review instead. Independent means a separate session
   or subagent that is given only the pull request, not the author's conversation. It posts its
   review on the pull request and says that it reviews under this rule.
3. It does not change a contract (`docs/engine-interface.md`, `docs/api.md`, the schema of
   `config/spread_model.yaml`) beyond the exact text of an accepted ADR. Until the feature
   freeze the manager accepts such an ADR under the maintainer's delegation of 16 November.
   Anything more waits for the maintainer.
4. If it changes `sim/`, `config/` or `scripts/data/`, the laptop GPU runner is online first.

**Documentation-only pull requests need green checks only.** That means: no file under `sim/`,
`api/`, `web/`, `deploy/`, `scripts/`, `config/` or `.github/` changes. Plans, briefs,
checkpoints, the report sources and the presentation files are in this group. The Bulgarian
texts are still approved by the maintainer before the submission (M-10).

How to merge: squash, so the pull request title becomes the commit. Then, in the same session,
restore the Linear states the merge changed (`shared/linear-workflow.md`), move the brief to
`tasks/done/` and remove the worktree. The agent that merges says so in a comment on the pull
request, with the name of the reviewer.

After the feature freeze of 27 November only fixes are merged: no new feature, however small.

The maintainer may merge or stop anything at any time. The rule ends on 4 December; after that
only the maintainer merges, as before.

### Shared files: how two agents avoid colliding

Some files are edited by tasks from both lanes. The rule for each:

| File | Rule |
|------|------|
| `web/e2e/mockApi.ts` | Codex owns it. Claude Code may add a mocked route or field that a web task needs, and names the change in the PR for Codex's review. |
| `.github/workflows/ci.yml` | Codex owns it. A task from the other lane that needs a CI step (for example the report PDF build) adds that one step in its own PR and names it for Codex's review. |
| `docs/runbook.md` | Codex owns it. Claude Code edits only the engine and data sections its task names. |
| `.env.example`, `deploy/.env.example` | The task that adds a variable documents it. One variable, one line, a safe placeholder. |
| `docs/api.md`, `docs/engine-interface.md` | Changed only by the task whose ADR approves the change, with exactly the approved text. |
| `docs/plan.md`, `agents/` | Changed in planning sessions and by the maintainer. A task does not edit them; it proposes in its checkpoint. |
| `checkpoints/`, `agents/tasks/` | Every agent adds its own files. Nobody edits another agent's checkpoint. |

Two tasks that touch the same source files are never open at the same time: Linear orders them
with "Blocked by". If you find two unblocked issues that would edit the same file, take one,
and comment on the other.

## Rules that apply to every agent

- Read `CLAUDE.md` or `AGENTS.md` at the repository root first.
- Stay inside your task's scope. If a change is needed outside it, write it in the
  checkpoint as a proposal, or open a separate task. Do not expand scope silently.
- Ask the maintainer when a brief is ambiguous. Do not invent requirements.
- Never commit secrets, data files, or AI attribution (see `shared/conventions.md`).
- Never commit personal data: the names, school, town, class, phone numbers, e-mail addresses or
  ЕГН of the author or the mentor, and no personal login names in commands. The repository is
  public. Documents use `{{key}}` placeholders filled at build time from the untracked
  `docs/report/bg/contacts.local.json` (`scripts/docs/private_fields.py`). Write "the author" or
  "the maintainer" in prose, and `<user>@homelab` or `$WILDFIRE_HOMELAB_SSH` in commands. CI runs
  `scripts/ci/check_private_data.py` on every pull request (WIL-149). The same applies to Linear
  issues and GitHub comments, which are public or synced.
- Use `$HOME` in local paths. Keep street addresses, signatures, declarations, EXIF data that
  identifies people, and generated PDF, DOCX and PPTX files out of Git. Check the visible text
  in screenshots and slide previews as well as their metadata before publishing them.
- Build the private NOIT submission outside the repository. Export the public sources with
  `git archive HEAD`, then add the completed Appendix 1 PDF and signed declarations from a
  separate private folder. Use `WILDFIRE_DOC_CONTACTS` to point the document builders at a local
  contacts file. Check both participants' required fields in the finished PDF. Only the private
  archive uploaded to edusoft may include those documents. Never upload it as a CI artifact.
