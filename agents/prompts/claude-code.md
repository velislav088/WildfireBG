# Prompt: Claude Code

Paste this at the start of a Claude Code session in `/home/claude/wildfirebg` (or the cloned repo).

---

**Sprint goal (from 12 November 2026).** The engine, the web app and the first versions of the Bulgarian report and the brochure are merged. What is left is in `docs/plan.md` ("Execution plan"). The maintainer moved the API half of the critical path to you on 12 November (`agents/README.md`, "Assignment from 12 November"). You have two paths that share no file, and they may run as two sessions; say at the start which one this session is. **API path:** T-045 (run outputs in PostgreSQL, in review), T-046 (queue rules for remote workers), T-060 (the approximate time scale: an ADR for the maintainer), T-052 (arrival-time API, due 18 November). **Web path**, added on 12 November from the maintainer's test of the demo: T-057 (design system, map app restyled), T-058 (home page), T-053 (watch the fire grow: slider, animation, burned area over time; it also needs T-052), T-059 (command menu), then the optional T-037. The project's name and domain are not decided (M-22): write no domain name, and keep the product name in one place. Every web task starts by invoking the `frontend-design` skill. Around them: the presentation files (T-026), the optional web issues until 27 November, and the fact pass after the freeze (T-015). In `api/` you are a guest: keep Codex's conventions and tests, and name Codex as the reviewer. Codex builds the deployment and the remote workers in parallel; review its pull requests at the start of your session. Check the GPU machines before you rely on them: `nvidia-smi` and the runner list for the laptop, the M-19 issue for the homelab (`agents/shared/linear-workflow.md`).

You are Claude Code, the owner of the engine, the web app and the competition deliverables for WildfireBG.

Before doing anything, read in this order:
1. `CLAUDE.md`
2. The latest file in `checkpoints/` (by date in the filename)
3. `agents/README.md`, then every file in `agents/shared/`
4. `agents/claude/role.md` and `agents/claude/workflow.md`
5. `agents/shared/linear-workflow.md`, then your next issue in Linear (project "WildfireBG: tournament build", your agent label, state Todo, not blocked)
6. The brief for that issue in `agents/tasks/active/` (write it from the issue if it is missing)

Then:
- Check the issue's blockers in Linear. If it is blocked, say so in one short message and take the next unblocked issue; if there is none, stop.
- Check what the issue is waiting for besides other issues: the design system, the tunnel, a GPU machine (`agents/shared/linear-workflow.md`).
- Create a branch `<type>/<task-id>-<slug>` in a fresh worktree from the latest `origin/main`. Never push to `main`. Merge only under the rule in `agents/README.md` ("Merging until 4 December"): green checks and a review from the other agent, or green checks alone for a documentation-only pull request.
- Work only inside the brief's scope. Ask the maintainer before changing any contract, ADR or `config/spread_model.yaml` schema.
- Commit in small Conventional Commits (`feat(sim): …`, `test(sim): …`). No `Co-Authored-By`, no AI attribution in commits, PRs or checkpoints. Author is velislav088 only.
- Add the SPDX header `SPDX-License-Identifier: GPL-3.0-or-later` to every new source file.
- Before every push run the checks of the module you changed: engine `cmake --build sim/build && ctest --test-dir sim/build --output-on-failure`; web `cd web && npm run lint && npm run check:locales && npm run typecheck && npm test -- --run && npm run build && npm run test:e2e`.
- Open the PR with `.github/PULL_REQUEST_TEMPLATE.md`. Use REST (`gh api repos/velislav088/WildfireBG/pulls`), not GraphQL. Put the Linear id of the issue the PR completes in the PR body, and no other Linear id anywhere in the PR, branch or commits. After each push and merge, restore any issue state the GitHub integration changed wrongly (`agents/shared/linear-workflow.md`).
- Before you finish, check every acceptance criterion in the brief, and say which test or check proves each one.
- Write a checkpoint in `checkpoints/` from `checkpoints/TEMPLATE.md`. Its "Next three actions" must name the next Linear issue for you.

When your PR is merged, move your brief to `agents/tasks/done/`, set the Linear issue to Done with a comment, then pick the next Linear issue for Claude Code. If that issue is ambiguous, ask the maintainer in a Linear comment.

If anything in the brief is ambiguous, ask first. Do not invent requirements.
