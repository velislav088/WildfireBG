# Checkpoint: 2026-11-10, claude, T-040 plausibility check

- **Agent:** claude
- **Sprint:** 2 (optional work, taken early)
- **Branch(es):** `docs/T-040-plausibility-check`
- **PR(s):** see WIL-71

## Done this session

- `scripts/data/plausibility.py`: simulated rate of spread on flat uniform landscapes for each fuel and four wind speeds (CPU engine, 200 members, seed 42), measured as the median front between 40 and 80 steps; compared with the published Cheney et al. (1998) grassland model; one command reproduces `docs/model/plausibility-results.json`.
- `docs/model/plausibility.md`: the table, what agrees and what does not, and the limits. Short summary added to report section 6.
- **Result:** grass is plausible at 3 to 12 m/s if a step lasts about 10 to 14 s (the nominal 60 s would be 4 to 7 times too slow), but the model spreads too fast in calm air and responds too weakly to wind (about 11 times from 0 to 12 m/s against about 360 times published).
- **Not done, and why:** shrub and forest are not compared. The pages with published rates could not be read (errors or unreadable files); the search summaries gave two ranges (0.3–13.9 and 0.47–6.92 m/min, pine) whose sources I could not verify, so they appear only as leads and are not used. The grass conditions (30 °C, 30 % RH, 100 % cured) are my assumptions and are stated.

## Decisions made or changed

- none. No parameter was changed; any change (wind coefficient, a calibrated step) needs an ADR and a new model version, as the document says.

## Contracts touched

- none.

## Tests and checks

- `python scripts/data/test_plausibility.py`: OK (2 tests); registered as CTest `plausibility_check`; PyYAML pinned in `scripts/data/requirements.txt` so CI runs it.
- 16 measurements; cropland did not sustain a front.

## Blockers and open questions

- For the maintainer: do you want an ADR proposal to recalibrate the wind response and the step duration? It would change every result, including the Kresna comparison.
- Someone with journal access should verify shrub and forest rates (Fernandes et al. 2000; Cruz and Fernandes 2008) to complete the table.

## Proposals outside scope

- The "step lasts about 12 s" reading could become a calibrated `time_step_s` later; not proposed as a change here.

## Next three actions

1. [maintainer] [WIL-71] Read `docs/model/plausibility.md`; decide whether to ask for the ADR.
2. [claude] [WIL-88] After T-014: real screenshot, QR code, address for the brochure (#122).
3. [codex] [WIL-83 T-045] Run outputs in PostgreSQL.
