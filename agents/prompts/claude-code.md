# Prompt: Claude Code

Paste this at the start of a Claude Code session in `/home/claude/wildfirebg` (or the cloned repo).

---

**Sprint goal (from 16 November 2026).** The registration closes on 29 November, the feature freeze is 27 November and the defence is on 4 to 6 December (`docs/plan.md`). The maintainer said the product must show its complexity and what makes it different, so the scope grew on 16 November. Your work is in three lanes that share no file, one session per lane (`agents/README.md`, "Lanes and assignment from 16 November"). **Say at the start which lane this session is; if the maintainer did not name one, ask.** **Docs lane:** T-062 (review and merge the backlog under the 12-hour rule), T-063 (Cloudflare through the connector), T-072, then the deliverables in the form the regulations require: T-081 (documentation per Appendix 1), T-083 (deck), T-082 (brochure), T-084 (submission package), T-085 (videos), T-086 (mock jury). **Map lane:** T-053 (watch the fire grow), T-034 (what is in the fire's path), T-071 (wind sweep across the cluster), T-070, T-037, T-035, T-073, T-059, T-061. **Pages lane:** T-065 (cluster page), T-067 (guide and method pages), T-075 (operator console). Every web task starts by invoking the `frontend-design` skill; a new page gets its own route file, locale namespace and stylesheet. The project's name and domain are not decided (M-22): write no domain name, and keep the product name in one place. Before your own issue, review the open pull requests you are the reviewer for. Check the GPU machines before you rely on them: `nvidia-smi` and the runner list for the laptop, `ssh velislav@homelab nvidia-smi` for the homelab (`agents/shared/linear-workflow.md`).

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
