# T-043: Repository clean-up: branches, stale files, issue and label hygiene

- **Status:** Done (9 November 2026)
- **Owner:** agent:codex
- **Sprint:** 1
- **Depends on:** none
- **Linear issue:** WIL-76
- **Related ADRs:** none
- **Branch:** `chore/T-043-repo-cleanup`

## Goal

The repository is tidy for reviewers: no leftover branches, no stale files,
no half-closed issues.

## Scope

Delete only proven merged branch heads and clean disposable worktrees; preserve
all unmerged/dirty work and private local data. Archive completed briefs, audit
tracked files and ignore rules, fix dead documentation links, and clean issue metadata.
No source change, history rewriting, force-push or repository setting change.

## Acceptance criteria

Verbatim from Linear:

- [x] A list in the PR (or checkpoint) of everything deleted and everything deliberately kept.
- [x] `git branch -r` shows only `main` and open PR branches.
- [x] Docs links still resolve (run the repository link check).
- [ ] CI is green.

## How to test

Compare fresh remote heads against fresh open PR head refs; verify merged-head
proofs and main merge-commit reachability. Run the temporary Markdown link-target
checker, ignore probes, tracked-file size scan, whitespace checks and full CI.
Detailed inventory: `docs/process/repository-cleanup.md`.

## Notes for the agent

REST used for remote ref/label deletions. Squash-merged local heads require exact
merged-PR proof; any unmatched/extra commits remain. No forced worktree removal.
Retained private/cache worktrees and recently active sessions are listed explicitly.

## Done when

PR merged and main CI green; final evidence recorded in Linear.
