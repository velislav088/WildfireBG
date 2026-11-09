# T-033: Triage the ten Dependabot dependency PRs (#46 to #55)

- **Status:** Done — PR #62 merged; main CI 42583867702 passed
- **Owner:** agent:codex
- **Sprint:** 1
- **Depends on:** none
- **Linear issue:** WIL-65
- **Related ADRs:** none
- **Branch:** `chore/T-033-dependabot-triage`

## Goal

Decide each of the ten dependency PRs deliberately so the project is stable at the
1 December feature freeze.

## Scope

Review and merge or close #46–#55, add explicit major-version ignore rules, record
release-note and CI evidence. Do not edit dependency versions by hand.

## Acceptance criteria

Verbatim from Linear:

- [x] Major-version bumps (vite 6 to 8, react and @types/react, react-i18next 15 to 17, @testing-library/jest-dom 6 to 7, @vitejs/plugin-react 4 to 6) are not merged before the freeze unless something needs them. Close each with a comment and add an ignore rule for that major in `.github/dependabot.yml`.
- [x] Minor and patch bumps (pytest, uvicorn, pyyaml, httpx, psutil) are merged only if the PR's CI is fully green and the release notes show no change for our use.
- [x] After the last merge, one full CI run on `main` is green, including the Playwright job.
- [x] No PR is left open without a comment.

## How to test

Inspect every PR head and check conclusion before merging. Refresh older PR branches so
the current Playwright workflow runs. Require all enabled jobs to succeed and no failed,
cancelled or pending check. Verify one full main CI run after the final merge.
Parse the Dependabot YAML and inspect the ignore ranges.

## Notes for the agent

Do not edit dependency versions by hand; merge or close Dependabot PRs. Record decisions
and source release notes in the checkpoint. Existing configured GPU skips are expected.

## Done when

The repository definition of done holds; merge the ignore-rule PR and observe green main.
