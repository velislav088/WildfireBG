# Kresna 2017 back-test v2: the plan (frozen before any run)

Linear WIL-173. Rules: ADR-0029, section 4 (items 18 to 20). The first back-test is in
[`validation.md`](validation.md) and stays there, beside this one.

**Status: pre-registration.** This page is merged before the engine runs on these inputs. No v2 run
exists at the time of writing. `scripts/data/backtest_v2.py` is the same protocol as code. The
**registration** is the commit that adds this page to `main`. Its full hash is written on WIL-174 before the
first run and is given to every command. The code refuses to work unless this page, the scoring code, the
inputs, the config and the engine source are identical to that commit. So this page is never
edited afterwards: results and corrections go into `validation.md`.

## Question

Back-test v1 missed (Jaccard 0.00 at the primary setting), with a guessed ignition and a guessed wind.
Does model 0.4, started from the first satellite detection and driven by recorded wind, put the fire
where the satellites saw it over the next 48 hours, better than assuming that it does not move?

## What was already known when this was written

- The FIRMS key test of 10 December 2026 showed two detections of 24 August 2017, 10:51 UTC.
- The full detection list was then downloaded to build the inputs, so the number and time of the
  detections at each overpass (table below) were known.
- Four 3-hour runs of model 0.4 on the Kresna landscape, with 500 members, checked the public site on
  24 December ([checkpoint](../../checkpoints/2026-12-24-claude-0.4-rollout.md)). Their expected burned
  area was 1 to 17 ha. They used the site's landscape (2019 fuels), not these inputs, and were not compared
  with any observation.
- The observed scar, and the results of back-test v1 and of its fitted reconstruction, were known.
- Until 24 December the detections of this fire were selected by their distance to the observed scar. The
  rule below replaced that before any run. Time zero, the ignition and the 96 scored detections are the
  same under both rules.
- **Never computed:** any score of model 0.4 on these inputs. The engine has not run on them.
- **Computed but never seen: the scores of "no spread".** On 24 December the scoring code was tested five
  times with made-up model rasters, all zeros and all ones, against the real detections and the real scar.
  "No spread" does not depend on the model, so its real hit rate and Jaccard index were computed too. They
  were written to temporary files that were deleted, and only the scores of the made-up rasters were shown.
  A search of the session log and of the reviewer's logs found no score of "no spread".
- **Computed and seen: the scores of two circles, an empty one and one as large as the whole tile.** Their
  masks are the same as the two made-up rasters, so the scores shown are also theirs. They say nothing new:
  an empty area scores 0, and the whole tile hits every detection and has the scar's share of the tile as
  its Jaccard index. The circle of a real run has the model's area, which is not known yet.
- **This departs from item 18 of [ADR-0029](../decisions/ADR-0029-real-time-and-wind-series.md)**, which
  wants the protocol merged before any scoring. The thresholds were written before the first of these tests
  and have not changed since. Later tests use made-up observations. Knowing that "no spread" had been
  computed, the maintainer decided on 24 December to go ahead with this fire. The circle equivalence was
  identified after that decision.
- The speed of a 28,800-step run was measured on synthetic terrain.

## Model, frozen

| Item | Value |
|---|---|
| Model | `0.4-calibrated`, `config/spread_model.yaml` as merged in `bdeca14` (PR #222) |
| Config SHA-256 | `d0ee30f1f8bfcf4f04001619d0e385b133471e3faa60dc0ecc2fdcea0f71273d` |
| Engine | 0.3.0, built by `backtest_v2.py build` in a new directory, with fixed options, from engine source identical to the registration. The commit, the options and the SHA-256 of the program are recorded, and only that program is started. The compilers must be MSVC and NVIDIA nvcc. Their versions and the full command for every source file are recorded too, and environment variables that change the compiler or its flags are refused |
| Device | CUDA on the RTX 5050 Laptop GPU, for both sets. Windows, MSVC, target compute capability 12.0. The primary run is repeated on the CPU reference engine (see "Before a verdict is published") |
| Time step | 6 s on the 30 m grid |

The model was calibrated against published spread models ([`calibration.md`](calibration.md)), not
against this fire. Nothing is refitted before or after this test.

## Window, time zero and ignition

- **Time zero: 24 August 2017, 10:51 UTC**, the earliest VIIRS (S-NPP) overpass with a detection of this
  fire. The previous VIIRS pass was at 01:09 UTC, and Terra passed at 10:02 UTC; neither detected it.
- **Window:** the 48 hours after time zero, 2,880 minutes, 28,800 steps.
- **Ignition cell: row 194, column 337** (41.81610 N, 23.17974 E, shrub): the burnable cell nearest the
  mean of the ten time-zero detection centres. The engine takes one ignition cell.
- The ten detections are input only and are never scored. They mark a satellite overpass, not the
  place or time where the fire began. By 10:51 the fire already covered several pixels, so a start from
  one cell begins behind the real fire.

## Wind

Hourly 10 m wind of the ERA5 reanalysis, from the Open-Meteo archive (`models=era5`, m/s, UTC), for the
ERA5 cell of the ignition point (41.75 N, 23.25 E). Open-Meteo gives the direction the wind blows **from**; the engine
takes the direction it blows **toward**, so 180° is added, modulo 360. Entry 0 is the hour that
contains time zero, and each later hour starts at its offset from time zero: 49 entries. The engine reads
the directions against grid north, which is within about 1.5° of true north here.

**This is a weak input.** An ERA5 cell is about 25 km across, far coarser than the gorge. The speeds are
0.2 to 2.1 m/s, and 44 of the 49 are below 2 m/s, the lower end of the range the model was calibrated
for, so every run is flagged `outside_calibrated_domain`. Press reports speak of strong, turning wind,
which this series does not show. It is used as it is.

## Fuels

The 2016 epoch of the same Copernicus land cover, as ADR-0029 item 19 asks, with the same class table,
grid and elevation as the Kresna landscape. **It is not fully independent of the fire.** An epoch uses
satellite data from the year before to the year after, so the 2016 epoch also saw September to December
2017. Every result that uses it is labelled **"2016 fuels, made partly from images after the fire"**.
Inside the scar, 52 % of the cells have another class in 2019 than in 2016, against 0.3 % outside it. This
shows that the 2019 layer changed much more; it does not show that the 2016 layer is free of the burn.

## Runs (fixed now)

500 members each, as in v1. All start at the ignition cell above, with the ERA5 series and the 2016
fuels, except for the one thing named.

| Runs | Seed | What changes | Use |
|---|---|---|---|
| **primary** | 42 | – | **decides the verdict** |
| seed-43, seed-44 | 43, 44 | the random seed | shows the noise; can make the verdict inconclusive |
| ignition-01 to -10 | 101 to 110 | the ignition: the burnable cell nearest each time-zero detection, in manifest order | reported |
| fuels-2019 | 42 | the 2019 fuels, labelled "fuels after the fire" | reported |
| calm | 42 | no wind | reported |

Fifteen runs. One more row is computed from the ten ignition runs, **all-ten-starts**: 1 − ∏(1 − p),
the chance that at least one of ten independent starts burned the cell. It shows how much the
single start matters. It is reported and not graded. Its circle is centred on the primary ignition cell.

The engine returns at most six horizons per call and there are twelve overpasses, so each run is two
calls that differ only in `horizons_min`. Their final rasters must be byte-identical.

## Scores

**Detections of this fire.** A FIRMS detection (VIIRS S-NPP or MODIS, any confidence) counts when its
centre is inside the Kresna landscape, the 15.4 km tile that was fixed in November for v1. The observed
scar is not used for this, because it is scoring data. The other three detections in the FIRMS box are
outside the tile. The whole time-zero overpass is left out of the scores.

**Timing.** Each detection is a rectangle centred on it, `scan` × `track` km, sides along the grid. For
each overpass in the window, the model's state is the burn probability at that minute. A detection is a
**hit** when at least one cell that overlaps its rectangle has p ≥ 0.5. The score is the **hit rate**: hits
divided by detections, pooled over the twelve overpasses. It says how much of what the satellites saw was
covered by the predicted area at that time. It gives credit to a cell that the model burned too early, so
it is not an arrival-time error. It is also reported per overpass, and for the 23 detections of the two
overpasses in the first three hours on their own.

| UTC | Minutes after time zero | Satellite | Detections | Minutes since the previous overpass |
|---|---|---|---|---|
| 24 Aug 11:44 | 53 | Aqua | 6 | 53 |
| 24 Aug 12:31 | 100 | S-NPP | 17 | 48 |
| 24 Aug 19:32 | 521 | Terra | 1 | 419 |
| 24 Aug 21:10 | 619 | Terra | 2 | 98 |
| 25 Aug 00:49 | 838 | S-NPP | 35 | 66 |
| 25 Aug 09:09 | 1,338 | Terra | 2 | 466 |
| 25 Aug 10:32 | 1,421 | S-NPP | 8 | 84 |
| 25 Aug 10:49 | 1,438 | Aqua | 1 | 16 |
| 25 Aug 12:12 | 1,521 | S-NPP | 5 | 84 |
| 25 Aug 20:15 | 2,004 | Terra | 1 | 468 |
| 26 Aug 00:26 | 2,255 | Aqua | 1 | 248 |
| 26 Aug 00:30 | 2,259 | S-NPP | 17 | 2 |

96 detections in all, 35 of them from one overpass. The last column is the timing uncertainty that
ADR-0029 asks for: the gap to the previous overpass of any of the three satellites that covered the place,
with or without a detection (to about 3 minutes). It is a sampling interval. An overpass without a
detection does not prove that the place was not burning.

**Shape.** The Jaccard index between the cells with p ≥ 0.5 at 48 hours and the Sentinel-2 scar
(2,174.8 ha). The scar is from images of 22 August and 1 September, so it is the **final** scar of a fire
that burned for five to six days. This measures overlap with the eventual scar, not with the fire at 48
hours: a perfect 48-hour prediction can score below 1. Thresholds 0.3 and 0.7 are also reported.

**Two references, scored in the same way.** A score means little until it is compared with something
that needs no model:

- **No spread:** the cells of the ten time-zero footprints, unchanged for 48 hours. It asks whether the run
  adds anything to the first satellite picture. It starts with an advantage: ten footprints against the
  model's one cell.
- **Circle:** the cells nearest the ignition cell, burnable or not, as many as the model has at p ≥ 0.5 at
  that moment. Ties take the lowest row, then the lowest column. It has the model's size but no terrain,
  fuel or wind, so it asks whether the model puts that area in a better place. It exists only for
  p ≥ 0.5.

**Not scored.** Pixels without a detection are not misses: smoke, cloud and weak fire hide a burning
area. The predicted area outside every footprint is reported in hectares: the cells with p ≥ 0.5 at 48
hours that are in no footprint of this fire, counting the ten time-zero footprints too.

## Pass and fail

| Score | Pass (all must hold) | Fail (any one is enough) |
|---|---|---|
| **Timing** (hit rate) | at least 0.50; at least 0.10 above "no spread"; above the circle | below 0.25; or not above "no spread" |
| **Shape** (Jaccard at p ≥ 0.5) | at least 0.30; above the circle; above "no spread" | below 0.15; or not above "no spread" |

Anything between is **inconclusive**. Scores are compared as exact fractions of counts, not after
rounding. With 96 detections, 0.50 is 48 hits, 0.25 is 24, and the margin of 0.10 is 10 hits.

The verdict is made in this order:

1. The primary run gets one grade for timing and one for shape.
2. If seed 43 or seed 44 gives another grade for a score, that score becomes inconclusive.
3. The back-test **fails** if either score fails, **passes** if both pass, and is inconclusive otherwise.

Where the numbers come from. They are our own criteria, set by reasoning with published
work as a guide, not from a run:

- **Published scores.** Filippi, Mallet and Nader (2014, doi:10.5194/nhess-14-3077-2014) ran four spread
  models on 80 Corsican fires with automatic inputs and no tuning. For each fire, their Table A1 gives the
  best Jaccard index of the four models. Their simulations use the observed final area twice, to stop the
  fire and to set the resolution, which ours does not know. From that table we computed a median of 0.265
  and quartiles of 0.16 and 0.41 (linear interpolation).
- **Shape, pass at 0.30:** above that median, reached by 28 of those 80 fires, and above 0.23, the
  best that our own search found for this fire with the answer known (v1, Part 3).
- **Shape, fail below 0.15:** about their lower quartile, and close to the best guess of v1 (0.11).
- **Timing, pass at 0.50:** at least half of what the satellites saw is covered. This is our own choice. We
  found no published value of the same measure to compare it with.
- **Timing, fail below 0.25:** three of every four detections missed.
- **Margin of 0.10 over "no spread":** ten detections, a visible gain and not one or two pixels. It can still
  come from a single overpass, because neighbouring detections are not independent, so the table per
  overpass is always shown with it.

**What we expect.** At this wind the calibrated speeds ([`calibration.md`](calibration.md)) are 0.2 to 0.3
m/min in forest and 0.8 to 1.2 m/min in shrub on flat ground: about 0.6 to 0.8 km and 2.4 to 3.4 km in 48
hours. Four fifths of the landscape is forest. A Jaccard of 0.30 needs at least 652.5 ha of the scar, so a
fire that stays mostly in forest is likely to fail on shape. The model has no crown fire and no spotting. The
thresholds are not lowered for this.

## Before a verdict is published

1. **CPU against CUDA.** The primary run on the CPU: the largest difference, over all cells of the 12
   overpass rasters and the 48-hour raster, must be at most 5 of the 500 members (0.01).
2. **Repeat.** All runs, the CPU check and the scoring are done once more from a clean checkout, with a
   second build of the engine. Every score must be identical, compared as counts of cells, detections and
   burned members, and the CPU check must pass again. Areas in hectares are rounded for display and are
   not compared. The counts of **all-ten-starts** are compared like the others.

The first scoring writes scores and grades per run, marked provisional. Only the comparison with the repeat
writes a verdict. If either check fails there is **no verdict**, and the scores of both sets are published
with the reason.

## Rules

1. Every run in the table is reported, including the worst, with the label of its fuels. None is
   added, dropped or replaced.
2. If a call of the engine crashes, or a run does not match its request, the whole set is void and is run
   again in a new directory with the same requests. Every void set is reported with its call log.
3. A mistake found later is corrected in a dated entry in `validation.md` with the reason, and both
   results are kept.
4. `config/spread_model.yaml` does not change because of this result.
5. The results go into `validation.md` beside v1, whatever they are, and into `backtest-v2-results.json`.
   The pinned inputs and all four output directories (CUDA and CPU, first set and repeat, with requests,
   rasters, manifests and call logs) are archived outside git and offered for download. `validation.md`
   gives the link and SHA-256 of each archive, and the results file gives the SHA-256 of each
   set's `complete.json`, which lists the hash of every file.
6. After a fail, an inconclusive result or no verdict, the wording "in 3 hours" in the app and the
   documents stays cautious. After a pass it may say that the model met a bar set in advance on one fire.
   One fire is not a validation in either case.

## Limits

- One fire, one ignition cell, one coarse wind series, one dry-day fuel moisture (scenario D1L1).
- No suppression, crown fire or spotting in the model. The real fire was fought from the first day.
- The tile that selects the detections was placed around this fire in November, knowing where it was.
- Footprints ignore the turn of the satellite's track, about 10 to 15°.
- The scar has an uncertainty of about 20 % from its dNBR threshold.

## Input files

Sources, URLs, dates and licences are in
[`backtest-v2-inputs.json`](../../data/landscapes/kresna/backtest-v2-inputs.json) and
[`sources.md`](../data/sources.md). On 24 December 2026 everything was downloaded and built again from
nothing, and every downloaded file matched its hash of 11 December.

| Input | SHA-256 |
|---|---|
| `backtest-v2-inputs.json` (this pins the rest) | `64d972874d24ac1cc8ae985be27c33fec06cd6e1cee022b23d4d6a8ce1e9be4a` |
| FIRMS VIIRS S-NPP, 121 rows | `b99f904ac211cb2341b9620edd873cb46026769f8dc45f84a983145dc42b0e30` |
| FIRMS MODIS, 21 rows | `193a67fa67d236199e95980f718c0de35002c5b4e5d3d12d5f752cb191614ac5` |
| Overpasses, 85 granules | `a4d4c70db2430b7a3d16ecf620a767f4072e74479f2bbbe33afa16d3ecf7f997` |
| ERA5 wind, raw answer | `14a0f173eca0ac0b2c10481b450a6d2f0d2656434d0d5332d04350960d52f9fe` |
| 2016 landscape manifest | `1b6dc6bd8146b20df37d388f242ba38b7581df327bf611d4a51504deb30cae18` |
| 2019 landscape manifest | `ca2ce0773548b663947bacf7f185331c751be72e9f16e549aff20877d1326eeb` |
| Observed scar raster, 24,164 cells | `913303315b35097d36a8584563c95a2b11847057f1f4977942401657fe6058a2` |

## Commands

The inputs are built with the exact commands in [`scripts/data/README.md`](../../scripts/data/README.md).
Then:

```
R=<registration>
python scripts/data/backtest_v2.py build --registration $R --build <new directory>
python scripts/data/backtest_v2.py run --registration $R --build <directory> --out <set>
python scripts/data/backtest_v2.py run --registration $R --build <directory> --out <cpu set> --device cpu
python scripts/data/backtest_v2.py score --registration $R --runs <set> --cpu-runs <cpu set> \
    --out docs/model/backtest-v2-results.json
# the same four commands in a clean checkout, then:
python scripts/data/backtest_v2.py confirm --registration $R \
    --results docs/model/backtest-v2-results.json --repeat <results of the repeat>
```
