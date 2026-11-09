# Checkpoint: private repository blocker recheck

**Privacy: NO-GO.** Posted with endpoint evidence on WIL-78.

- Agent: codex; branch `docs/T-044-privacy-recheck`.
- A: done implementation, PR #106 merged; current main GPU verification pending.
- B: blocked (maintainer): Tailscale NoState/no peers and unresolved SSH homelab.
- C: API complete in PR #107; web remains with Claude.
- D: blocked on C merging (codex); separate branch/ADR follows.
- E: done: NO-GO. Updated `docs/process/private-readiness.md` with fresh evidence.
- F: short homelab runner setup update pending in its own branch.

## Fresh evidence

Plan omitted; billing-summary 404 with missing user scope. No Pro/Student benefit,
expiry, remaining allowance or budget proved. Ten completed CI runs/all attempts:
56 rounded hosted-job minutes, mean 5.6; this is workload, not account allowance.
Main remains protected:false; private-plan enforcement requires qualifying plan.
Linear read/comments and GitHub CLI access work, but app enumeration returns 403,
so each app's private repository selection remains unverified. Homelab could not
be reached over Tailscale; script result and authenticated future clone unavailable.

Rechecked primary GitHub billing/protection/app docs. No visibility, protection,
budget, repository setting or installation permission was changed. The original
history scan is retained as prior evidence, not represented as a fresh scan.

## Next three actions

1. [maintainer] WIL-78: supply plan/budget, app private access and protection evidence.
2. [maintainer] WIL-80: restore tailnet/SSH, execute sm75 check and retain result.
3. [codex] WIL-34: finish the API merge and continue run idempotency separately.
