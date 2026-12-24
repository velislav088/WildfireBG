# Numbers in the Bulgarian documentation and where each comes from

Every number in `report.md` appears in the English report (`../report.md`) or its appendix with the
same value. Section numbers below are those of the Bulgarian text (Appendix 1 of the regulations); the
English source is named by its own section. Comma is the decimal separator in the Bulgarian text and a
full stop in the English one.

The numbers are those of model 0.3-provisional (`config/spread_model-0.3.yaml`), as in both reports. The
comparison of the two engines (speed and equality), the web app timings and the eleven planned Kresna
runs were measured on 0.2-provisional, which gives the same results. The live model is 0.4-calibrated
([`calibration.md`](../../model/calibration.md)).

| Bulgarian section | Number | English source |
|---|---|---|
| 4.1 | 500 members; 350 of 500 gives 0.70 (also 4.4) | report §2 "One simulation and an ensemble" |
| 4.2 | dates 8, 9, 9 to 10 and 12 to 17 November 2026 | report §8 "Stages" (from the commit history of `main`) |
| 4.4 | cell size 30 m; 8 neighbours; wind coefficient 0.07, slope coefficient 1.5; model version `0.3-provisional` | report §2 "Cells and steps", "Parameters"; `../../model/spread-model.md` |
| 4.5 | tolerance 0.01; five scenarios; seeds 11, 22, 33; 500 members; 15 runs, maximum difference 0; the same on a GTX 1660 under Linux | report §4 "Equivalence result" |
| 4.5 | 5 % wind change gives differences 0.16 to 0.23 | report §4 |
| 4.5 | 512 × 512 cells of 30 m, 500 members, 400 steps, median of 5; AMD Ryzen 7 260; 4.61 s / 0.347 s / 13.3×; 2.01 s / 0.205 s / 9.8×; "9.8 to 13.4 times" is the range of the four rows of the report's speed table (13.4× is the `synthetic-01` row at 6 m/s) | report §4 "Speed" |
| 4.5 | seven automated CI jobs (including the dependency audit), an eighth for the GPU; 26 decision records; 76 / 178 / 170 / 73 / 34 / 178 test definitions (engine, API, web, browser, deployment, scripts), from `../../testing.md` (generated, checked in CI) | report §8 "Every change is tested" |
| 4.5 | hourly rate limit and `429`; size and grid caps; trusted `X-Forwarded-For` hops | report §8 "Security against common attacks" |
| 4.5 | Copernicus DEM GLO-30; land cover 100 m, 2019; CC BY 4.0 | report §5 |
| 4.6 | 500 members, wind 6 m/s toward 225° (Figure 2) | report §3 Figure 2 caption |
| 4.6 | 12 s per step; "≈ 80 min" for 400 steps; good to about a factor of two; far too short for Kresna | report §2 "Limits"; ADR-0023 point 7. **The Bulgarian wording awaits the maintainer's approval, M-10** |
| 4.3, 4.4, 4.6 | three workers (Homelab CPU, Homelab GTX 1660, Laptop RTX 5050); heartbeat every 15 s; the public address `https://homelab.tail2580a5.ts.net`; Figure 3 is a screenshot of `/cluster` taken on 2 December 2026 (the laptop was off at that moment) | report §1 "Where to try it", §3 "Workers on three machines"; `../../api.md` (`GET /v1/workers`); live `/v1/workers` |
| 4.7 | 500 members in under half a second: 0.347 s and 0.205 s on the RTX 5050 | report §4 "Speed" |
| 4.7 | observed area 2,175.6 ha at dNBR 0.10; Jaccard 0.00 (primary, threshold 0.5) and 0.11 (best of eleven) | report §6 "The comparison"; `../../model/validation.md` |

Not in this text any more, but still in the English report: the thresholds of the observed area
(about 400 ha), the Gikov and Dimitrov figure of 2,111 ha, the predicted 2,700 to 3,200 ha, and the rough
speed check against Cheney et al. (1998). They were cut for the five-page limit.

The Bulgarian text rounds nothing differently from the English one. If a number changes in the English
report (for example the test counts, T-015), change it here and in `report.md` in the same
pull request.
