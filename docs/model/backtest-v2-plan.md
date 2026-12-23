# Kresna 2017 back-test v2: the plan (frozen before any run)

Linear WIL-173. Rules: ADR-0029, section 4 (items 18 to 20). The first back-test is in
[`validation.md`](validation.md) and stays there, beside this one.

**Status: pre-registration.** This page is merged before the engine runs on these inputs. No v2 run
exists at the time of writing. Nothing below changes after a result is seen. `scripts/data/backtest_v2.py`
is the same protocol as code, and its `run` command refuses to start unless this page, the scoring
code, the inputs and the config are identical to `origin/main`.

## Question

Back-test v1 missed (Jaccard 0.00 at the primary setting), with a guessed ignition and a guessed wind.
Does model 0.4, started from the first satellite detection and driven by recorded wind, put the fire
where the satellites saw it over the next 48 hours, better than assuming that it does not move?

## What was already known when this was written

- The FIRMS key test of 10 December 2026 showed two detections of 24 August 2017, 10:51 UTC.
- The full detection list was then downloaded to build the inputs, so the number and time of the
  detections at each overpass (table below), and that all of them are within 1 km of the scar, were known.
- The observed scar, and the results of back-test v1 and of its fitted reconstruction, were known.
- **Not computed:** any hit rate or Jaccard index of model 0.4, of "no spread" or of a circle on these
  inputs. The scoring code was tested with rasters of all zeros and all ones only, and with only the
  model's own score printed. The speed of a 28,800-step run was measured on synthetic terrain.

## Model, frozen

| Item | Value |
|---|---|
| Model | `0.4-calibrated`, `config/spread_model.yaml` as merged in `bdeca14` (PR #222) |
| Config SHA-256 | `d0ee30f1f8bfcf4f04001619d0e385b133471e3faa60dc0ecc2fdcea0f71273d` |
| Engine | 0.3.0, built from `main` after this page is merged; `sim/src/` last changed in `42bcb89` |
| Device | CUDA. The primary run is repeated on the CPU reference engine; every raster must agree within 0.01 |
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

Hourly ERA5 10 m wind from the Open-Meteo archive (`models=era5`, m/s, UTC) for the ERA5 cell of the
ignition point (41.75 N, 23.25 E). Open-Meteo gives the direction the wind blows **from**; the engine
takes the direction it blows **toward**, so 180° is added, modulo 360. Entry 0 is the hour that
contains time zero, and each later hour starts at its offset from time zero: 49 entries.

**This is a weak input.** An ERA5 cell is about 25 km across, far coarser than the gorge. The speeds are
0.2 to 2.1 m/s, and 44 of the 49 are below 2 m/s, the lower end of the range the model was calibrated
for, so every run is flagged `outside_calibrated_domain`. Press reports speak of strong, turning wind,
which this series does not show. It is used as it is.

## Fuels

The 2016 epoch of the same Copernicus land cover, with the same class table, grid and elevation as the
Kresna landscape. An epoch uses satellite data from the year before to the year after, so the 2016 epoch
also saw September to December 2017, after the fire. It is called "fuels of 2016", and not claimed to be
free of the burn. Inside the scar, 52 % of the cells have another class in 2019 than in 2016, against
0.3 % outside it. That is why the 2019 layer is not used for the primary run.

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
single start matters. It is reported and not graded.

The engine returns at most six horizons per call and there are twelve overpasses, so each run is two
calls that differ only in `horizons_min`. Their final rasters must be byte-identical.

## Scores

**Detections of this fire.** A FIRMS detection (VIIRS S-NPP or MODIS, any confidence) counts when its
footprint is within 1 km of the observed scar. The other three detections in the box are more than 20 km
away, so the result does not depend on the 1 km.

**Timing.** Each detection is a rectangle centred on it, `scan` × `track` km, sides along the grid. For
each overpass in the window, the model's state is the burn probability at that minute. A detection is a
**hit** when at least one cell of its rectangle has p ≥ 0.5. The score is the **hit rate**: hits divided
by detections, pooled over the twelve overpasses. It is also reported per overpass, and for the two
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

96 detections in all. The last column is the timing uncertainty: the gap to the previous overpass of
any of the three satellites that covered the place, with or without a detection (to about 3 minutes).

**Shape.** The Jaccard index between the cells with p ≥ 0.5 at 48 hours and the Sentinel-2 scar
(2,174.8 ha). The scar is from images of 22 August and 1 September, so it is the **final** scar of a fire
that burned for five to six days. This measures overlap with the eventual scar, not with the fire at 48
hours: a perfect 48-hour prediction would score below 1. Thresholds 0.3 and 0.7 are also reported.

**Two references, scored in the same way.** A score means little until it is compared with something
that needs no model:

- **No spread:** the cells of the ten time-zero footprints, unchanged for 48 hours.
- **Circle:** the cells nearest the ignition, as many as the model has at p ≥ 0.5 at that moment. It has
  the model's size but no terrain, fuel or wind.

**Not scored.** Pixels without a detection are not misses: smoke, cloud and weak fire hide a burning
area. The predicted area outside every footprint is reported in hectares.

## Pass and fail

| Score | Pass (all must hold) | Fail (any one is enough) |
|---|---|---|
| **Timing** (hit rate) | at least 0.50; at least 0.10 above "no spread"; above the circle | below 0.25; or not above "no spread" |
| **Shape** (Jaccard at p ≥ 0.5) | at least 0.30; above the circle; above "no spread" | below 0.15; or not above "no spread" |

Anything between is **inconclusive**. The back-test **passes** only when both scores pass, **fails** when
either fails, and is inconclusive otherwise. The primary run decides. If seed 43 or 44 gives another
grade, that grade is reported as inconclusive.

Where the numbers come from. They were set by reasoning and from published work, not from a run:

- **Published scores.** Filippi, Mallet and Nader (2014, doi:10.5194/nhess-14-3077-2014) ran four spread
  models on 80 Corsican fires with automatic inputs and no tuning. For each fire, their Table A1 gives the
  best Jaccard index of the four models. We computed from it a median of 0.27 and quartiles of 0.16 and
  0.42. Their simulations stop at the observed area, which ours does not know.
- **Shape, pass at 0.30:** above that median, reached by about a third of those fires, and above 0.23, the
  best that our own search found for this fire with the answer known (v1, Part 3).
- **Shape, fail below 0.15:** about their lower quartile, and close to the best guess of v1 (0.11).
- **Timing, pass at 0.50:** most of what the satellites saw is where the model put the fire. The best of
  their four models predicted 41 % of the places that burned. Ours must do better than that, because
  touching a footprint with one cell is easier than matching a place.
- **Timing, fail below 0.25:** three of every four detections missed.
- **Margin of 0.10 over "no spread":** about ten detections. Detections of one overpass are neighbours, so
  a smaller difference could come from one overpass.

**What we expect.** At this wind the calibrated speeds ([`calibration.md`](calibration.md)) are 0.2 to 0.3
m/min in forest and 0.8 to 1.2 m/min in shrub on flat ground: about 0.6 to 0.8 km and 2.4 to 3.4 km in 48
hours. Four fifths of the landscape is forest. A Jaccard of 0.30 needs at least 652 ha of the scar, so a
fire that stays in forest will fail on shape. The model has no crown fire and no spotting. The
thresholds are not lowered for this.

## Rules

1. Every run in the table is reported, including the worst. None is added, dropped or replaced.
2. A run that crashes for a technical reason may be repeated with the same request. This is reported.
3. A mistake found later is corrected in a dated entry with the reason, and both results are kept.
4. `config/spread_model.yaml` does not change because of this result.
5. The results go into `validation.md` beside v1, whatever they are, and into
   `backtest-v2-results.json`. The whole set is repeated once from a clean checkout, and the scores must
   be identical.
6. After a fail or an inconclusive result, the wording "in 3 hours" in the app and the documents stays
   cautious. After a pass it may say that the model met a bar set in advance on one fire. One fire is not
   a validation in either case.

## Limits

- One fire, one ignition cell, one coarse wind series, one dry-day fuel moisture (scenario D1L1).
- No suppression, crown fire or spotting in the model. The real fire was fought from the first day.
- Footprints ignore the turn of the satellite's track, about 10 to 15°.
- The scar has an uncertainty of about 20 % from its dNBR threshold.

## Input files

Sources, URLs, dates and licences are in
[`backtest-v2-inputs.json`](../../data/landscapes/kresna/backtest-v2-inputs.json) and
[`sources.md`](../data/sources.md). On 24 December 2026 everything was downloaded and built again from
nothing, and every hash matched.

| Input | SHA-256 |
|---|---|
| `backtest-v2-inputs.json` (this pins the rest) | `c243aead96b9597c86db82cae6d310e12c66bfc2ef88f8d09a74969ffa3ddfe6` |
| FIRMS VIIRS S-NPP, 121 rows | `b99f904ac211cb2341b9620edd873cb46026769f8dc45f84a983145dc42b0e30` |
| FIRMS MODIS, 21 rows | `193a67fa67d236199e95980f718c0de35002c5b4e5d3d12d5f752cb191614ac5` |
| Overpasses, 85 granules | `a4d4c70db2430b7a3d16ecf620a767f4072e74479f2bbbe33afa16d3ecf7f997` |
| ERA5 wind, raw answer | `14a0f173eca0ac0b2c10481b450a6d2f0d2656434d0d5332d04350960d52f9fe` |
| 2016 landscape manifest | `1b6dc6bd8146b20df37d388f242ba38b7581df327bf611d4a51504deb30cae18` |
| 2019 landscape manifest | `ca2ce0773548b663947bacf7f185331c751be72e9f16e549aff20877d1326eeb` |
| Observed scar raster, 24,164 cells | `913303315b35097d36a8584563c95a2b11847057f1f4977942401657fe6058a2` |

## Commands

The inputs are built as in [`scripts/data/README.md`](../../scripts/data/README.md). Then:

```
python scripts/data/backtest_v2.py run --engine <wildfire-sim> --out data/runs/backtest-v2
python scripts/data/backtest_v2.py run --engine <wildfire-sim> --out data/runs/backtest-v2-cpu \
    --device cpu --only primary
python scripts/data/backtest_v2.py score --runs data/runs/backtest-v2 \
    --out docs/model/backtest-v2-results.json
```
