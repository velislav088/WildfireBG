# Checkpoint: 2026-11-10, claude, T-011b Kresna comparison

- **Agent:** claude
- **Sprint:** 2 (done early)
- **Branch(es):** `docs/T-011b-kresna-comparison`
- **PR(s):** see WIL-45

## Done this session

- Committed the plan (ignition, wind, durations, thresholds, rules) **before** any run (`e92ff0d`), then ran the eleven runs and scored them with the new `scripts/data/compare_burned_area.py` (3 unit tests).
- Wrote the results into `docs/model/validation.md` and quoted them unchanged in report section 6.
- **Result:** poor overlap. Primary run Jaccard 0.00 at 0.5; best of eleven 0.11 (wind toward 90°). The assumed ignition cell is about 1 km outside the observed scar, which lies mostly east of it.
- Correction recorded: the plan said "twelve runs"; the table has eleven. All eleven were run.

## Decisions made or changed

- none. No parameter or config change.

## Contracts touched

- none.

## Tests and checks

- `python scripts/data/test_compare_burned_area.py`: OK (3 tests). Engine built in Release; Kresna rasters rebuilt and matched the committed manifest; perimeter rebuilt: 2,175.6 ha, 24,164 cells (unchanged).
- Runs: CPU, 500 members, seed 42; 100 steps 0.6 s, 400 steps 9 to 14 s, 1000 steps 45 s on the maintainer's laptop under load.

## Blockers and open questions

- For the maintainer: the honest number is poor. Options: keep it as reported (recommended), or obtain a surveyed ignition point and the 2017 wind record and add a second dated entry. Parameters must not be tuned to raise it.
- M-09 is Done (go); nothing else blocks.

## Proposals outside scope

- Wind record for 24 to 29 August 2017 (weather station data) for a fairer re-run.

## Next three actions

1. [maintainer] [WIL-45] Read `docs/model/validation.md`; decide whether to chase ignition and wind data.
2. [claude] [WIL-87 T-049] Bulgarian report; it must quote this result as written.
3. [claude] [WIL-89 T-051] Step 2 after #115 is approved and the laptop runner is online.

## Notes for the next session

- Run outputs are in `data/runs/` (ignored by git). Python venv for the data scripts was created outside the repo.
