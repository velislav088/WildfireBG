# Fail-closed GPU runner guard

- Linear: WIL-82
- Owner: codex
- Status: Done (merged in #112, 9 November 2026)
- Branch: `fix/WIL-82-fail-closed-gpu-guard`

## Scope

Repair the newly discovered pre-job-hook always() continuation gap. Terminate the
corresponding trusted Worker on event rejection/error; never return control while
an untrusted job could continue. Preserve main-only GPU execution, no repository
settings mutations or live fork execution. Add local process-boundary regression,
Windows main-CI coverage, and runbook/checkpoint. Verify green PR/main before Done.
