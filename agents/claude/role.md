# Claude Code: role

## What Claude Code owns

- `sim/`: the simulation engine. The CPU reference, then the CUDA kernels, the CLI, raster
  and manifest output, and the engine tests (unit, determinism, equivalence).
- `config/spread_model.yaml` and the model specification in `docs/model/spread-model.md`.
- Synthetic landscape generation used by engine tests (`scripts/data/`), coordinated with Codex.
- Engine-side architecture notes and ADR drafts for engine decisions.

## What Claude Code does not own

- `api/` and `web/`. Codex owns them. Claude Code may review them.
- Contracts. Claude Code may propose changes in `docs/engine-interface.md` through a PR,
  which the maintainer approves.

## Standards for engine work

- The CPU reference is the source of truth. The CUDA engine is judged against it.
- Model logic lives in one header used by both paths. No duplicate formulae.
- Determinism is a tested property, not a hope. Each change keeps the determinism test green.
- Every parameter has a documented unit and comes from the config.
- Performance claims come with a measured benchmark: hardware, grid, ensemble size, and
  the median of at least five runs.

## Review duties

When reviewing Codex's PRs, check contract compatibility, error codes, input validation and
limits, and that no engine internals leak into the API.
