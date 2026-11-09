# Checkpoint: 2026-11-09, claude, T-011a Kresna perimeter (window 2, item 3)

## Waiting on the maintainer

1. WIL-80: the sm75 result is not pasted yet, so WIL-75 stays In Review (items 1 and 2 skipped).
2. WIL-74, PR #79: no review and no screenshot approval yet. Approval is the merge gate.
3. WIL-42 (M-09): a perimeter now exists (below). Decide go/no-go for WIL-45 and WIL-36.
4. WIL-41 (M-08): report length and format.

- **Agent:** claude
- **Branch(es):** `feat/T-011a-kresna-dnbr` (merged)
- **PR(s):** #97 merged, `main` green

## Done

- WIL-44 T-011a is Done. `scripts/data/make_kresna_perimeter.py` uses Sentinel-2 L2A dNBR,
  22 Aug minus 1 Sep 2017, threshold 0.1, at 20 m. It gives 2,175.6 ha, and 24,164 cells
  (2,174.8 ha) on the Kresna grid, inside the tile.
- Cross-check against Gikov and Dimitrov (2019): 2,111, 1,947.9 and 1,795.4 ha at thresholds
  0.1, 0.15 and 0.2, against 2,175.6, 1,955.9 and 1,779.3 ha here. Details in `docs/data/sources.md` D5.
- Inputs are pinned by SHA-256. A rebuild from an empty cache reproduced the same GeoJSON hash.
  The unit test caught a sieve-refills-clouds bug, which is now fixed.

## Notes

- Credit line "Contains modified Copernicus Sentinel data 2017" is in sources.md D5, not in
  `docs/data/ATTRIBUTION.md`. The web footer shows the ATTRIBUTION text exactly, and the perimeter
  is not shown in the app. Add it there too if the report or slides show the perimeter.
- Build the perimeter locally with the README commands. Outputs go to the ignored `data/raw/`
  and `data/landscapes/kresna/`.

## Next

1. [claude] WIL-40 T-022: the next report section (validation data).
2. [claude] WIL-50 T-015: facts pass. WIL-52 T-026: outline and Q&A.
