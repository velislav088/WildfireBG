# Checkpoint: homelab runner runbook

**Privacy: NO-GO.** Current evidence is in the privacy recheck and on WIL-78.

- Agent: codex. Branch: `docs/T-042-homelab-runner`.
- A: GPU repair merged in PR #106, main verification pending.
- B: blocked (maintainer): local Tailscale NoState/no peers; SSH host unresolved.
  No GTX 1660 result and no runner registration claimed. Posted on WIL-80/WIL-75.
- C: API PR #107; web remains Claude-owned.
- D: blocked on C merging (codex).
- E: done: NO-GO, evidence/report PR #108.
- F: done documentation: short access, check-only/full and runner setup instructions
  in runbook; public main/manual restriction, no PR/fork execution, optional job
  and external pre-job allowlist. Activation still depends on real homelab access.

## Verification

Checked commands against the existing sm75 script and GitHub's runner hook docs.
Existing check-only/full commands and result filename are retained. No secrets or
data added. Documentation-only follow-up; normal PR checks apply.

## Next three actions

1. [maintainer] WIL-80: restore access, run the script, retain its result file.
2. [codex] WIL-75: register optional sm75 runner only after real check succeeds.
3. [claude] WIL-75: add benchmark row only from the real result.
