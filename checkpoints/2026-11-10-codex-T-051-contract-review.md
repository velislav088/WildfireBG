# Checkpoint: 2026-11-10, codex, T-051 contract review

- **Agent:** codex
- **Sprint:** 1
- **Branch:** `docs/T-051-arrival-time-adr` (review changes on `docs/T-051-review`)
- **PR:** #115

## Completed

- Located existing step-1 work in PR #115 and Linear WIL-89; continued that proposal rather
  than opening a duplicate. The maintainer requested T-051 in this session, authorizing this
  targeted takeover of the engine lane. The engine owner reviews the handoff next session.
- Read CPU end-of-step application and CUDA first-success atomic claim. Both use steps
  starting at 1, with the initial ignition at 0.
- Clarified ADR-0021: equal burn counts do not imply equal arrival sums. The proposed
  1e-3 tolerance is a test requirement, with comparison coverage and mismatch diagnostics.
- Kept the ADR Proposed. No engine implementation or accepted contract was changed.

## Implementation handoff after contract approval

1. Before modifying the engine, capture burn-probability checksums for fixed CPU and CUDA
   requests with the old binary. Preserve the requests, seed, configuration and landscape
   checksums so the regression checks compare against independent recorded baselines.
2. Add 64-bit integer arrival sums beside burn counts. CPU records each newly ignited cell
   once after deduplication; CUDA records only on the successful first-ignition atomic claim.
   Initial ignition contributes step 0. Do not add or reorder random draws.
3. Convert sum/count using double precision then float32; emit -1 for count 0. Write the
   extra raster with the same grid/georeferencing and expose it in the additive manifest list.
4. Test tiny hand-computable scenarios (including never-burned cells and end-of-step timing),
   unchanged probability checksums, same-device byte determinism, and CUDA equivalence.
   Check the no-data value and GeoTIFF metadata, not just pixel arithmetic.
5. Record CPU and CUDA benchmark timings against their old baselines using the documented
   benchmark parameters. No CUDA or benchmark result may be inferred from CPU results.
6. Supply a small arrival fixture in `sim/tests/fixtures/` and document its exact path,
   file name, no-data value and manifest entry for T-052. API and web work remain separate.

## Checks and blockers

- `git diff --check`, SPDX and Conventional Commit checks are the local documentation gates.
- Fresh PR CI must pass after this review update.
- The task requires maintainer approval of the proposed contract before step 2. The approval
  request must point to PR #115 and its actual proposed semantics.
- GitHub reports `wildfirebg-rtx5050` offline. GPU equivalence, old CUDA baseline capture and
  CUDA benchmarking remain unverified. Bring the runner online before an engine merge.
- WIL-89 remains In Progress. Opening or merging the documentation PR does not complete the
  task; restore its state if the GitHub integration incorrectly marks it Done.

## Next actions

1. [maintainer] Approve or amend the ADR-0021 contract proposal in #115.
2. [codex, engine-lane takeover] Implement and test step 2 after that approval.
3. [maintainer/codex] Enable GPU validation and record benchmark evidence before marking
   WIL-89 Done; then hand the fixture and contract details to WIL-90 T-052.
