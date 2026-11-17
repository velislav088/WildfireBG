# Numbers in the Bulgarian report and where each comes from

Every number in `report.md` appears in the English report (`../report.md`) or its appendix with the
same value. Section numbers below are those of the English report. Comma is the decimal separator in the
Bulgarian text and a full stop in the English one.

| Bulgarian section | Number | English source |
|---|---|---|
| 2 | cell size 30 m; 8 neighbours | report §2 "Cells and steps" |
| 2 | wind coefficient 0.07, slope coefficient 1.5; model version `0.3-provisional`; five fuel classes | report §2 "Parameters" |
| 2 | 500 members; 350 of 500 gives 0.70 | report §2 "One simulation and an ensemble" |
| 3 | 69 / 53 / 24 / 7 / 46 test cases (section 8 of the Bulgarian text) | report §8 table |
| 3 | RTX 5050 laptop GPU, GTX 1660 | report §4 (benchmark hardware, "Equivalence result") |
| 4 | the same 15 runs repeated on a GTX 1660 under Linux, same result | report §4 "Equivalence result" |
| 3 | 500 members, wind 6 m/s toward 225° (Figure 2) | report §3 Figure 2 caption |
| 4 | tolerance 0.01; five scenarios; seeds 11, 22, 33; 500 members; 512 × 512 | report §4 "Equivalence result" |
| 4 | 15 runs, maximum difference 0; 5 % wind change gives 0.16 to 0.23 | report §4 |
| 4 | 4.61 s / 0.347 s / 13.3×; 3.30 s / 0.276 s / 11.9×; 5.15 s / 0.383 s / 13.4×; 2.01 s / 0.205 s / 9.8× | report §4 speed table |
| 4 | 512 × 512 cells of 30 m, 500 members, 400 steps, median of 5; AMD Ryzen 7 260; target 5× | report §4 "Speed" |
| 4 | 1.26 s against 6.95 s (Kresna, engine) | report §4, last paragraph |
| 5 | centre 41.8 N, 23.15 E; 512 × 512 cells of 30 m; land cover 100 m, 2019; CC BY 4.0 | report §5 |
| 6 | fire 24–30 August 2017; images of 22 August and 1 September; 2,175.6 ha at dNBR 0.10 | report §6 |
| 6 | 2,111 ha (Gikov and Dimitrov, 2019); thresholds move the area by about 400 ha | report §6 table and text |
| 6 | eleven runs; Jaccard 0.00 (primary, threshold 0.5) and 0.11 (best, wind toward 90°); 6 m/s toward 225°, 400 steps | report §6 "The comparison"; `../../model/validation.md` |
| 6 | predicted about 2,700 to 3,200 ha against 2,175 ha; about 1 km; about 20 % | report §6; `../../model/validation.md` |
| 6 | Cheney et al. (1998); about 12 s per step (the scale since model 0.3-provisional); the earlier 60 s was about 4 to 6 times too slow | report §6 "A rough speed check"; `../../model/plausibility.md` |
| 2 | 12 s per step; "≈ 80 min" for 400 steps; good to about a factor of two; far too short for Kresna | report §2 "Limits" (the Bulgarian sentence of basis of ADR-0023 point 7; **wording awaits the maintainer's approval, M-10**) |
| 8 | five automated checks, one sixth for the GPU | report §8 "Every change is tested" |

The Bulgarian text rounds nothing differently from the English one. If a number changes in the English
report (for example the test counts at the freeze, T-015), change it here and in `report.md` in the same
pull request.
