# ADR-0006: Conventional Commits and generated release notes

- **Status:** Accepted
- **Date:** 2026-11-08

## Context

The maintainer wants release notes without manual effort. Release notes can only be
generated reliably if commit messages carry structured meaning.

## Decision

- **Commit subjects follow Conventional Commits:**
  `<type>(<scope>)!: <summary>`, with types `feat, fix, perf, refactor, docs, test,
  build, ci, chore, style, revert` and scopes `sim, api, web, config, docs, scripts, ci, agents`.
  Breaking changes use `!` and a `BREAKING CHANGE:` footer.
- **Enforcement:**
  - CI (`scripts/check_commits.sh`) checks every commit in a pull request.
  - Pre-commit has a `commit-msg` hook doing the same check locally.
  - PRs are squash-merged, so the PR title becomes the commit subject. The PR template
    says so.
- **Release notes:** `git-cliff` (configuration `cliff.toml`) reads the history since the
  last tag and writes `CHANGELOG.md` and the GitHub release body. The release workflow
  (`.github/workflows/release.yml`) runs on tags matching `v*`.
- **Versioning:** Semantic Versioning. `feat` is a minor bump, `fix` is a patch bump,
  `!` is a major bump. Pre-1.0 versions (`0.x`) may change contracts with an ADR.
- **CHANGELOG.md is generated.** Nobody edits it by hand.

## Consequences

- Good commit subjects are now a requirement, not a style preference. CI rejects bad ones.
- No release-note writing step. The cost is discipline in commit subjects, which is cheap.
- Commits must not include AI attribution trailers. The maintainer wants commits
  authored under the maintainer's account only.

## Alternatives considered

- **release-please.** Strong, but opens release PRs and tracks versions in files. More
  machinery than needed for a solo project.
- **Hand-written changelog.** Accurate but costs time at the moment time is scarcest.
- **semantic-release.** Node-centric; the repository is multi-language.
