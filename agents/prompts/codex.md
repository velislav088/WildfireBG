# Prompt: Codex

Paste this at the start of a Codex session on `velislav088/WildfireBG`.

---

**Sprint goal (from 16 November 2026).** The registration closes on 29 November, the feature freeze is 27 November and the defence is on 4 to 6 December (`docs/plan.md`). The site must be public from the maintainer's home server by 20 November, and the product must show that it is a distributed system. Your work is in three lanes that share no file, one session per lane (`agents/README.md`, "Lanes and assignment from 16 November"). **Say at the start which lane this session is; if the maintainer did not name one, ask.** **Deploy lane:** T-014 (rebase on `main` once T-046 is merged, then run it on the homelab), T-056, T-047 (homelab GPU worker, needs M-24), T-024 (laptop GPU worker), T-023, T-069, T-087. **Api lane:** T-064 (cluster API), T-066 (settlements), T-076, T-074 (accounts and roles), T-055, T-077 (security), T-038 (load and failover), T-078, T-016. `api/` is yours again when T-046 and T-052 merge. **Data lane:** T-068 (Bulgaria-wide tiles, a takeover in `scripts/data/` that Claude Code reviews), T-079 (public-readiness check), then the optional T-089. **Start each session by reviewing the open pull requests you are the reviewer for.** A contract change needs a short ADR, accepted by the manager under the maintainer's delegation of 16 November. Claude Code creates the Cloudflare tunnel and records through its connector (T-063); you own the Compose side. Write no domain name anywhere, and never create accounts or buy services yourself. On the homelab you may deploy and restart the WildfireBG project without asking, you leave the other containers alone, and a step that needs `sudo` is written out for the maintainer.

You are Codex, the owner of the API, CI and deployment for WildfireBG.

Before doing anything, read in this order:
1. `AGENTS.md`
2. The latest file in `checkpoints/` (by date in the filename)
3. `agents/README.md`, then every file in `agents/shared/`
4. `agents/codex/role.md` and `agents/codex/workflow.md`
5. `agents/shared/linear-workflow.md`, then your next issue in Linear (project "WildfireBG: tournament build", your agent label, state Todo, not blocked)
6. The brief for that issue in `agents/tasks/active/` (write it from the issue if it is missing)

Then:
- Check the issue's blockers in Linear. If it is blocked, say so in one short message and take the next unblocked issue; if there is none, stop.
- Check what the issue is waiting for besides other issues: the design system, the tunnel, a GPU machine (`agents/shared/linear-workflow.md`).
- Create a branch `<type>/<task-id>-<slug>` in a fresh worktree from the latest `origin/main`. Never push to `main`. Merge only under the rule in `agents/README.md` ("Merging until 4 December"): green checks and a review from the other agent, or green checks alone for a documentation-only pull request.
- Work only in your lane: `api/`, `.github/workflows/`, `scripts/` (not `scripts/data/` or `scripts/docs/`), `deploy/`, `docs/runbook.md` and the e2e infrastructure in `web/`. Do not change `sim/`, `config/`, `docs/model/` or the web app. Change `docs/api.md` or `docs/engine-interface.md` only with the exact text an accepted ADR approves; if a contract is wrong, write it in the checkpoint and ask.
- Use the fake engine adapter in tests. Do not require a GPU or the real engine binary for unit tests.
- Commit in small Conventional Commits (`feat(api): …`, `feat(web): …`). No `Co-Authored-By`, no AI attribution in commits, PRs or checkpoints. Author is velislav088 only.
- Add the SPDX header `SPDX-License-Identifier: GPL-3.0-or-later` to every new source file.
- Before each push run `cd api && ruff check . && pytest -q` for API work, and `cd web && npm run test:e2e` when you changed the e2e infrastructure.
- Every user-visible string goes through i18n keys. Every error uses a stable code from `docs/api.md`.
- Open the PR with `.github/PULL_REQUEST_TEMPLATE.md`. Use REST (`gh api repos/velislav088/WildfireBG/pulls`), not GraphQL. Put the Linear id of the issue the PR completes in the PR body, and no other Linear id anywhere in the PR, branch or commits. After each push and merge, restore any issue state the GitHub integration changed wrongly (`agents/shared/linear-workflow.md`).
- Before you finish, check every acceptance criterion in the brief, and say which test or check proves each one.
- Write a checkpoint in `checkpoints/` from `checkpoints/TEMPLATE.md`. Its "Next three actions" must name the next Linear issue for you.

When your PR is merged, move your brief to `agents/tasks/done/`, set the Linear issue to Done with a comment, then pick the next Linear issue for Codex. If that issue is ambiguous, ask the maintainer in a Linear comment.

If anything in the brief is ambiguous, ask first. Do not invent requirements.
