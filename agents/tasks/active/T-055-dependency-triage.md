# T-055: Triage the nine open Dependabot pull requests

- **Status:** In progress
- **Owner:** agent:codex; reviewer: Claude Code
- **Sprint:** 1
- **Depends on:** T-045 and T-046, both merged
- **Linear issue:** WIL-94
- **Branch:** `chore/T-055-dependency-triage`

## Goal and scope

Decide each of #83, #85–#92: merge permitted floor raises after current-main
validation, or close/defer major migrations with reasons. Record the decisions
in `docs/process/`. No code changes to make a major pass; no Dependabot config
change without maintainer agreement. Claude Code owns any web migrations.

## Acceptance criteria

- [ ] All nine originals merged/closed with one-line reasons in the triage note.
- [ ] Merge only with green applicable checks, latest-main rebase and session
  authorization under the repository merge rule.
- [x] Five major web PRs are already closed/deferred with recorded reasons;
  no major decoder upgrade without a real-browser run.
- [ ] Main green after final integration.

## How to test

Install exact proposed API floors in a dedicated venv. With PG_BIN configured,
run Ruff, formatting, pytest with worktree-local basetemp and pip check. Hosted
CI must pass and Claude Code reviews the replacement. Close originals only after
the replacement merges, then audit Linear states and verify main CI.

## Notes

One task branch combines the four floor-only diffs from current main. Original
bot PRs stay untouched until their change is integrated, then close as superseded.
The current session authorizes this queue and merge rule; do not ask again.
