# T-044: Private-repository readiness audit with a GO or NO-GO

- **Status:** Done — PR #77 merged; main CI 42586985984 passed
- **Owner:** agent:codex
- **Sprint:** 1
- **Depends on:** none
- **Linear issue:** WIL-77
- **Related ADRs:** none
- **Branch:** `docs/T-044-private-readiness`

## Goal

Audit full history, privacy, account/Actions capacity, private protection,
integrations, links, licences and authenticated clone access before the maintainer
changes visibility. Supply the public-again checklist.

## Scope

Read-only repository/account evidence and `docs/process/private-readiness.md`.
No repository settings, purchases, credential generation or history rewriting.
Stop and tell the maintainer first if any real secret is found.

## Acceptance criteria

From Linear (the issue explicitly corrects its M-17 reference to WIL-78):

- [x] A report in `docs/process/private-readiness.md` (or the checkpoint) with each check, its result and evidence.
- [x] A clear line: GO or NO-GO. For NO-GO, a list of blockers with owners.
- [x] A comment on WIL-78 (M-17) stating the result so the maintainer can act.
- [x] No secret value is written into the report. Findings are described, not pasted.

## How to test

Run gitleaks over all reachable history with redaction, inspect author and file
metadata, read GitHub APIs and primary product documentation. Record unavailable
evidence explicitly. Verify Markdown links and normal repository CI.

## Notes for the agent

Link the PR through a Linear comment, not open/maintainer issue IDs in the PR body.
Only the maintainer changes visibility. Audit completion can have a NO-GO outcome.

## Done when

Audit/report and requested comment complete, PR merged and main CI green.
