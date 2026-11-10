# Checkpoint: 2026-11-10, claude, T-018 web half

- **Agent:** claude
- **Sprint:** 1
- **Branch(es):** `feat/T-018-landscape-bounds-web`
- **PR(s):** see WIL-34; T-051 step 1 is #115 (waits for the maintainer's approval of the contract text)

## Done this session

- Confirmed #113, #114 and #79 merged with green `main`; the GPU runner `wildfirebg-rtx5050` is still offline.
- T-051 step 1: ADR-0021 (arrival-time output) and the additive change to `docs/engine-interface.md`, PR #115. Step 2 (engine code) waits for approval and for the laptop runner.
- T-018 web half: the map draws the tile's rectangle from the API `bounds`; the view and the overlay use them (computed box kept as fallback); a click outside the rectangle shows the translated `ignition_outside_landscape` message, sets no point and sends no request.

## Decisions made or changed

- ADR-0021: proposed (not yet accepted).

## Contracts touched

- `docs/engine-interface.md`: proposed additive output (PR #115).
- `docs/api.md`: none. `config/spread_model.yaml`: none.

## Tests and checks

- `npm run lint`, `check:locales` (90 keys), `typecheck`, `npm test -- --run` (46 passed), `npm run build`, `check:budget` (116.0 KiB of 120), `npm run test:e2e` (32 passed, plus the new extent assertion in `flows.e2e.ts`).
- Existing tests that clicked a fixed point were moved inside the mocked tile; the landscape tests click the centre of the shown tile.

## Blockers and open questions

- Maintainer: approve the ADR-0021 contract text on #115 (gate: 13 November).
- Laptop must be on with the runner online before T-051 step 2 is merged (it changes `sim/`).

## Proposals outside scope

- None.

## Next three actions

1. [maintainer] [WIL-89 T-051] Approve #115.
2. [claude] [WIL-86 T-048] Simulation length control.
3. [claude] [WIL-45 T-011b] Kresna comparison; then WIL-87 T-049.

## Notes for the next session

- Mocked `MapView` in `landscapes.test.tsx` clicks the centre of `props.view`; use `test outside click` for the outside case.
