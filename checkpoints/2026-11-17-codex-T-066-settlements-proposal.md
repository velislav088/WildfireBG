# Checkpoint: 2026-11-17, codex, settlements contract proposal

- **Agent:** codex
- **Session length:** ongoing sprint session
- **Sprint:** 1
- **Branch(es):** `feat/T-066-landscape-places`
- **PR(s):** #149, draft

## Done this session

- Checked queue blockers: T-024 still waits for T-014; T-047 still waits for
  T-014, T-024 and M-24. Commented without changing maintainer states.
- M-24 comments already confirm the linger command was run on 16 November.
  Recorded that no repeat sudo is needed; BIOS power-on remains open. The
  session explicitly gates T-047 on the whole M-24 being Done.
- Claimed ADR-0026 by opening a draft containing its reservation before replacing
  the reservation with the full proposal. Checked main and open PR numbering.
- Restored the missing T-066 brief from the issue. Proposed a pinned sidecar,
  explicit provenance, ODbL attribution and exact cacheable GeoJSON endpoint.
- Checked OSM/OSMF primary licence and attribution sources before any data use.
  No data fetched; no source, API contract or UI implementation changed.

## Decisions made or changed

- ADR-0026 is Proposed. Manager acceptance remains required.

## Contracts touched

- `docs/api.md`: none; proposed exact text is in ADR-0026 only.
- `docs/engine-interface.md`: none.
- `config/spread_model.yaml`: none.

## Tests and checks

- Reservation push: Ruff and format pass; API 213 passed, 3 skipped in 98.37 s,
  one existing deprecation warning. Shared environment read-only; worktree
  PYTHONPATH and basetemp, PG_BIN configured. No editable install repointed.
- Proposal push repeats the mandatory pre-push API checks; record result on PR.
- `git diff --check` passes. No runtime acceptance claim from documentation.

## Blockers and open questions

- Manager must accept the exact endpoint and sidecar rules. Implementation
  stays in this task PR and waits to avoid colliding with T-064's open contract
  and mocked routes.
- Real pinned Kresna output and implementation review remain outstanding.

## Proposals outside scope

- Consumer T-034 must display OSM attribution when it shows the derived points.

## Next three actions

1. [claude manager] WIL-107 T-066: accept or correct ADR-0026 on #149.
2. [codex] WIL-107 T-066: implement only after acceptance and serialized shared edits.
3. [codex] WIL-108 T-068: check blockers and prepare its independent tiles ADR.

## Notes for the next session

- No homelab operation or private deployment value entered the repository.
- #143 final-head hosted checks all pass; it still needs implementation review
  and real two-machine evidence. #147 main CI is green; T-056 correctly remains
  In Progress after restoring its integration-triggered Done state.
