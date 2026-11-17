# Checkpoint: 2026-11-17, codex, national tiles proposal

- **Agent:** codex
- **Session length:** ongoing sprint session
- **Sprint:** 2
- **Branch(es):** `feat/T-068-national-tiles`
- **PR(s):** #150, draft

## Done this session

- Checked T-068's relations: no formal blockers. Restored brief from live issue.
- Reserved ADR-0027 in a draft PR after checking main/open numbers, then wrote
  the full proposal. This is a scripts/data lane takeover reviewed by Claude Code.
- Proposed fixed overlapping ordinary landscapes, multi-DEM windows, deterministic
  ids, source pins, atomic/resumable builds, no-op verification, a national manifest,
  coverage audits and the explicit 23 November gate.
- Verified geoBoundaries primary API/metadata before choosing a boundary source.
  Source attribution/pinning must precede implementation data use.
- Read/answered Claude Code's #133/#135 draft reviews. The real deployment gates
  remain open. Flagged the T-062/T-058/T-014 prerequisite cycle in Linear without
  altering Claude-owned states or removing the blocker silently.

## Decisions made or changed

- ADR-0027 is Proposed, not self-accepted. No cut applied or date changed.

## Contracts touched

- `docs/api.md`: none.
- `docs/engine-interface.md`: none.
- `config/spread_model.yaml`: none.

## Tests and checks

- Reservation push: Ruff/format pass; API 213 passed, 3 skipped in 98.96 s,
  existing Starlette/httpx warning; PG_BIN set and basetemp in worktree.
- Proposal push repeats mandatory API checks; final result on PR.
- `git diff --check` passes. No pipeline/GPU/full-country evidence claimed.

## Blockers and open questions

- Manager acceptance required before pipeline changes.
- Home-server build blocked on Tailscale NoState; reconnect step recorded on M-19.
- Actual full build, per-tile engine validation, size/time and three CPU/CUDA
  comparisons remain outstanding. Future T-066 places pass also integrates here.

## Proposals outside scope

- Five named fallback regions are a proposal; maintainer decides the gate/cut.

## Next three actions

1. [claude manager] WIL-108 T-068: accept or correct ADR-0027 on #150.
2. [codex] WIL-108 T-068: implement after acceptance; record full home-server evidence.
3. [codex] WIL-110 T-076: check deployment blocker and address independent minor notes.

## Notes for the next session

- No model, engine, Kresna data or live host change.
- #143 implementation review has no blocking findings; minors answered. It stays
  draft for two-machine evidence. #149 awaits manager acceptance of ADR-0026.
