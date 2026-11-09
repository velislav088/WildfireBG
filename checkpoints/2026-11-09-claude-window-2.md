# Checkpoint: 2026-11-09, claude, window 2 (items 3 to 6)

## Waiting on the maintainer

1. **WIL-80 (M-19):** paste the GTX 1660 result. WIL-75 stays In Review. Items 1 and 2 were skipped.
2. **WIL-74, PR #79:** approve the redesign screenshots. It has no reviews yet. Item 7 (WIL-66, WIL-67)
   is blocked on this merge.
3. **WIL-42 (M-09):** the Kresna perimeter now exists. Decide go/no-go for the Jaccard comparison
   (WIL-45, WIL-36).
4. **WIL-41 (M-08):** report length and format. The report is not formatted yet.
5. **WIL-52:** read the report once and mark what you cannot explain. Those parts get plain answers
   in `docs/presentation/qa.md`; then WIL-52 can be Done.
6. **Attribution:** the line "Contains modified Copernicus Sentinel data 2017" is in
   `docs/data/sources.md` D5 only. Add it to `docs/data/ATTRIBUTION.md` if the slides show the perimeter.
7. **Duration control** in the app (from the earlier checkpoint), before the 1 December freeze.

- **Agent:** claude
- **Branch(es):** `feat/T-011a-kresna-dnbr`, `docs/T-022-validation-data`, `docs/T-015-facts-pass`,
  `docs/T-026-presentation-outline`, checkpoint branches. All merged.
- **PR(s) merged, all checks green (GPU skipped by design), `main` green after each:** #97, #98,
  #99, #100, #101, and this checkpoint.

## Done, by item

- **Item 3, WIL-44 T-011a: Done.** `scripts/data/make_kresna_perimeter.py` builds the perimeter from
  Sentinel-2 L2A dNBR (22 Aug minus 1 Sep 2017, threshold 0.1, 20 m): 2,175.6 ha, and 24,164 cells
  on the tile. It matches Gikov and Dimitrov (2019) within about 3 % at thresholds 0.1, 0.15 and 0.2.
  Inputs are pinned, and an empty-cache rebuild reproduces the same hash. A unit test is in CTest.
- **Item 4, WIL-40 T-022 (In Progress):** report section 6 now reports the prepared perimeter and the
  threshold table. Section 5 has the D5 row, and appendix E was updated. No accuracy figure is quoted.
- **Item 5, WIL-50 T-015 (In Progress, interim):** every number in the report and appendix was
  checked; the list of checks is in the body of #100. Fixed: the "2,199 ha" for the August fire in
  `docs/model/spread-model.md`. That figure is the total of the July and August fires; the August fire
  alone is 2,111 ha. Not verifiable yet: the GTX 1660 statements and the deployment address. A final
  pass is still needed at the freeze.
- **Item 6, WIL-52 T-026 (In Review):** outline (12 slides, 13 minutes, speaker notes), 29 Q&A
  answers, and the real-versus-simplified sheet in `docs/presentation/`.
- **Item 7:** not started; blocked on #79.

## Contracts touched

None.

## Notes

- I met the issue's acceptance (at least 25 questions) rather than the prompt's "ten".
- The Linear integration did not move issues wrongly this window. WIL-44 closed as intended.
- The paper's text was read from its CC BY 4.0 PDF. Fire dates are 24–30 August 2017. The July 2017
  fire (88.2 ha) is excluded by the 22 August pre-fire image.

## Next three actions

1. [maintainer] WIL-74 screenshots, WIL-80 result, WIL-42 go/no-go.
2. [claude] If M-09 says go: WIL-45 T-011b (Jaccard on the prepared raster), then report section 6.
3. [claude] After #79 merges: WIL-66 T-034, then WIL-67 T-035 (not after 27 November).
