# WIL-73: Triage Dependabot PRs 65 to 72

- **Status:** Done (9 November 2026)
- **Owner:** agent:codex
- **Sprint:** 1
- **Depends on:** none
- **Linear issue:** WIL-73
- **Related ADRs:** none
- **Branch:** chore/WIL-73-dependabot-triage

## Goal

Review each follow-up dependency PR and defer major migrations during the
tournament build. Merge compatible minor updates only with green checks.

## Scope

Dependabot configuration, individual PR decisions and recorded evidence.
No application source, contract, repository setting or purchase changes.

## Acceptance criteria

- [ ] Review PRs 65 through 72 individually, including release-note compatibility.
- [ ] Close major upgrades and add ignore rules for intermediate/new majors.
- [ ] Merge minor updates only with fully green applicable CI.
- [ ] Fix or remove nonexistent Dependabot labels.
- [ ] Record outcomes and unresolved work in a checkpoint.

## How to test

Parse .github/dependabot.yml and verify major-only ignores; compare its labels
with the repository label inventory. Run repository checks, then verify PR checks
and post-merge main CI. GPU job may be skipped by its existing availability gate.

## Done when

The shared definition of done holds; task PR is merged and main CI is green.
