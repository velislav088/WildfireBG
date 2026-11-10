# Checkpoint: landscape bounds API

**Privacy: NO-GO.** Plan/compute entitlement, private app access, main protection
and usable homelab access are unverified or absent. Evidence posted on WIL-78.

- Agent: codex. Branch: `feat/T-018-landscape-bounds`.
- A: GPU repair PR #106; main verification tracked separately.
- B: blocked (maintainer): Tailscale NoState/no peers; SSH cannot resolve homelab.
- C: API implementation done, pending review/merge. Web remains with Claude.
- D: blocked on C merge (codex); next independent task.
- E: done: NO-GO posted on WIL-78, no settings changed.
- F: short homelab registration runbook follow-up pending.

## Decision and implementation

Maintainer delegated M-05 in this session; recorded on WIL-25 and WIL-34.
ADR-0016 Accepted preserves ADR-0014's NW outer origin. Read-only
`bounds: {south, west, north, east}` appears in landscape items and run `grid`.
Kresna uses committed manifest bounds; synthetic manifests without bounds use
the four projected raster corners. Invalid metadata returns existing 503 code.
No engine/config, web or report changes. Claude has the field shape on WIL-34.

## Verification

Baseline 120 passed / 3 skipped. New listing/result tests first failed on missing
bounds. Final API suite: 128 passed / 3 skipped; ruff clean. Contract verifies
response-only bounds schema; tests cover all four corners, real Kresna manifest,
result parity, forbidden request field and malformed extents. Existing upstream
Starlette TestClient deprecation warning remains. Early local runs needed an
explicit writable pytest temp directory; no product fix was needed.

## Next three actions

1. [codex] WIL-34: merge API PR after checks; Claude completes the map separately.
2. [codex] run idempotency: separate ADR, branch and PR after the bounds merge.
3. [maintainer] WIL-80 / WIL-78: restore tailnet and clear privacy evidence blockers.
