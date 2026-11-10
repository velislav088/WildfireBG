# Landscape bounds implementation plan

**Goal:** Expose manifest-derived read-only landscape extents, preserving NW origin.
**Architecture:** Extend response models, load Kresna's published extent, compute
four-corner fallback for older synthetic manifests. Keep raster ignition validation.
**Tech stack:** FastAPI, Pydantic, rasterio, pyproj, pytest/PostgreSQL.
**Spec:** ADR-0016 and the delegated decision recorded on Linear M-05.

## Constraints and review focus

API/docs only; web work belongs to Claude. Stable errors, no engine/config change.
Check coordinate order, all four projected corners, malformed/nonfinite bounds,
result/listing parity and request rejection of response-only metadata.

## Steps

- [x] Add listing/result bounds tests, manifest reproduction and response-only test.
- [x] Run red: four failures on the absent bounds field.
- [x] Add Bounds response model and manifest/four-corner loading.
- [ ] Verify malformed metadata returns service_unavailable, run API suite and lint.
- [ ] Independently review, open one PR, merge with green checks and verify main.

## Decisions

Use manifest bounds as published, including its rounding, rather than recomputing
Kresna. Use four-corner envelope for synthetic manifests without bounds. Execute
inline under the session's instruction to continue without approval pauses.
