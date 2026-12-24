# Checkpoint: 2026-12-24, claude, the site and documents show model 0.4

- **Agent:** claude
- **Branch(es):** `feat/WIL-199-site-shows-0.4`

## Done this session

- The home page replays a new 0.4 run: grass at row 148, column 346, 6 m/s toward 225 degrees, 3 hours.
- The reading pages describe the calibrated model, in English and Bulgarian.
- The speed, the CPU/GPU comparison and the planned back-test runs name model 0.2, on which they were
  measured. The fitted back-test runs, the relief on `/kresna`, the deck and the Bulgarian documents are
  labelled as records of model 0.3. The two models give the same results; only the time per step differs.
- The real-app skill has a new script, `drive-pages.mjs`, and its `--hours 2` example is corrected.
- The demo recorder switches Kresna to the flat map, reads the full run id and refuses to encode a video
  whose runs used another model than its captions. Checked with short recordings on the real app.

## Decisions made or changed

- The maintainer moved the demo's ignition from row 110, column 305 to row 148, column 346. The first
  point gave 18 ha at a probability of at least 50 %, under the 20 ha gate, and 17 to 18 ha for three more seeds.
- The maintainer approved the Bulgarian sentences on 24 December. The fourth review then changed the
  `/method` introduction, added a note under the scores on `/kresna`, and corrected the date from which 0.4
  is live to 24 December.
- The home page may keep loading its 3D relief by itself, except with the browser's data saver on. The map
  page loads 3D code only when the view is opened. This is for WIL-185; nothing is built yet.

## Contracts touched

- None.

## Tests and checks

- 290 web tests, 145 mocked browser tests, the scripts and deck tests pass.
- Real app, English and Bulgarian: a 1 hour run (600 steps of 6 s, `calibrated-0.4`) and the pages at 360 px.

## Blockers and open questions

- The maintainer approves the later changes to the Bulgarian before the merge (the table on WIL-199).
- Model 0.4 failed the second back-test (WIL-174, `validation.md`, Part 4). Home, the guide, the method page
  and `/kresna` now say so, with the numbers of the primary run. The score of the run with the 2019 fuel map
  is left out on purpose. These Bulgarian sentences also wait for the maintainer.

## Proposals outside scope

- The live-demo script of the defence (`qa.bg.md`, `speaker-script.bg.md`, the demo slide) describes model
  0.3 and is now labelled so. It must be rewritten and rehearsed on 0.4 before the next defence.
- The speed-up of 9.8 to 13.4 times was measured on model 0.2. It has not been measured on 0.4.

- Eight home-page browser tests at once take 19 to 31 s each on the laptop, against a 30 s limit, on `main`
  as well. `npx playwright test --workers=4` passes and takes no longer.

## Next actions

1. [claude] [WIL-199] Merge, then run the real-app check on the merged commit.
2. [claude] [WIL-185] Write the ADR for serving a landscape's elevation.

## Notes for the next session

- `python scripts/docs/bake_home_demo.py` rebuilds the demo in a few seconds and stops if its area is
  outside 20 to 2,000 ha. It needs the Kresna rasters in `data/landscapes/kresna/`.
- With those rasters present, the local demo also serves the Kresna tile.
