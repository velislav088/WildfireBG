# What is real and what is a simplification

One page for the presentation. Source for every row: the report ([`docs/report/report.md`](../report/report.md))
and its appendix.

It describes model 0.3-provisional (`config/spread_model-0.3.yaml`), before the calibration. The
comparison of the two engines (speed and equality), the web app timings and the eleven planned Kresna
runs were measured on 0.2-provisional, which gives the same results. Since 24 December 2026 the live
model is 0.4-calibrated ([`calibration.md`](../model/calibration.md)).

## Real

| What | Detail |
|------|--------|
| Terrain | Copernicus DEM, real elevation of Kresna Gorge, 30 m grid. Slope comes from it. |
| Land cover | Copernicus land cover 2019, about 100 m effective resolution. Water, bare ground and towns never burn. |
| The 2017 fire | Burned area of the 24–30 August 2017 Kresna fire, rebuilt from Sentinel-2 images: 2,175.6 ha. A published study of the same fire found 2,111 ha. |
| Repeatability | The same seed gives the same map, tested byte for byte on the same compiler and platform. |
| GPU equals CPU | 15 recorded runs, maximum difference 0 per cell, on each of two GPUs (RTX 5050 and GTX 1660). |
| Speed | 9.8 to 13.4 times faster than one CPU thread, measured. |

## Simplified or assumed

| What | Simplification |
|------|----------------|
| Fire physics | A cellular automaton with three factors (fuel, wind, slope), not a physical fire model. |
| Parameters | Provisional, chosen for a readable demo, not fitted to real fires. |
| Fuel | Land-cover classes mapped to five fuel classes by an assumed table. |
| Wind | One constant speed and direction per run, set by the user. A button can fill it once with the current wind from Open-Meteo; the model does not read weather over time or wind shaped by terrain. |
| Moisture | One constant multiplier for the whole map. |
| Time | A step is about 12 seconds, a rough scale from one grass model (good to about a factor of two, not checked for forest). Not a calibrated amount of time. |
| Missing behaviour | No embers jumping ahead, no crown fire. |
| Probability | A share of simulated fires under this model, not a real-world chance. |
| Accuracy | Not validated. A first comparison with the 2017 fire overlaps poorly: Jaccard index 0.00 at the 0.5 threshold from an assumed ignition point and wind, 0.11 in the best of eleven runs. |
| Map placement | The overlay can be off by up to a few hundred metres at the tile's far edges. |
