# Prototype demo evidence (M-07)

Recorded on 9 November 2026 on the maintainer's laptop (Windows 11, Gigabyte A16,
NVIDIA GeForce RTX 5050 Laptop GPU). The stack ran from a fresh clone of `main` at
`32b1be8`, started with [the runbook](../runbook.md#run-the-demo-locally) as written:
prerequisites, `.env` with alternate ports because another app held 8000/5173, the
optional Kresna build, then `./scripts/dev/demo.ps1 start`. Health reported
`status: ok`, `database: ok`, engine `0.2.0`. `GET /v1/landscapes` listed
`synthetic-01` and `kresna`.

The browser runs were scripted with Playwright (Chromium headless shell 156) by
[`scripts/dev/demo_evidence.py`](../../scripts/dev/demo_evidence.py). It clicks the
map, reads the ignition the app shows, checks the fuel class under it in the
landscape's `fuel.tif`, sets the wind to 6 m/s (toward 225°, the default), and
submits. The app always sends 500 members and 400 steps. Raw records:
[`runs.json`](runs.json), [`runs-cuda-attempt.json`](runs-cuda-attempt.json).

## Runs

Wall time is measured in the browser, from the click on "Run simulation" until the
overlay image has loaded. Engine time is `runtime_ms` from the run's
`run_manifest.json`. Device is the `device` field of that manifest.

| Scenario | Run id | Landscape | Device | Members | Wall time | Engine time | Overlay rendered |
|---|---|---|---|---|---|---|---|
| a. Desktop, burnable point (fuel 1, grass) | `run_62208f26326f4a36b04ad49b211cdf79` | synthetic-01 | cpu | 500 | 13.7 s | 7.01 s | yes, 512 × 512 |
| b. Desktop, forest near the tile centre (fuel 3), 41.80225 N 23.15231 E | `run_735b542547d9461e977e184c955af621` | kresna | cpu | 500 | 8.5 s | 6.89 s | yes, 512 × 512 |
| c. Desktop, ignition outside the tile, 42.38251 N 22.03033 E | none, rejected with 422 before queueing | kresna | n/a | n/a | 0.08 s to the message | n/a | no; "Choose an ignition point inside the landscape." shown |
| d. Phone, 360 × 780, burnable point (fuel 1) | `run_9913f8337bf247469b313ca4864ca877` | synthetic-01 | cpu | 500 | 8.5 s | 6.96 s | yes, 512 × 512, no horizontal overflow |
| CUDA attempt, `WILDFIRE_ENGINE_DEVICE=cuda` in `.env`, as b | `run_bfdccabc590c4129a7628ce147e855b5` | kresna | **cpu** | 500 | 13.6 s | 7.13 s | yes |

No browser page errors in any run. No horizontal overflow at either width.

Run a's wall time includes the worker's first idle poll after start. The others
show the steady state of about 1.5 s of queueing, polling and decoding on top of
the engine.

**CUDA:** not supported by the adapter on `main`. The API passes no `--device` to the
engine and does not read `WILDFIRE_ENGINE_DEVICE`, so the run used the CPU. The
runbook also builds the engine with `-DWILDFIRE_ENABLE_CUDA=OFF`. Device selection is
WIL-29 (T-019).

## Screenshots

- a. [`screenshots/desktop-synthetic.png`](screenshots/desktop-synthetic.png)
- b. [`screenshots/desktop-kresna.png`](screenshots/desktop-kresna.png), also Figure 2 of the report
- c. [`screenshots/desktop-outside.png`](screenshots/desktop-outside.png)
- d. [`screenshots/phone-360-synthetic.png`](screenshots/phone-360-synthetic.png)

Desktop screenshots are full-page at 1280 × 800, including the attribution footer.
They were reduced to a 256-colour palette to keep them small. Map tiles
© OpenStreetMap contributors.

## Known limit seen in b

The overlay is placed axis-aligned from the tile's north-west corner. The Kresna
grid is UTM zone 34N, about 1.4° from true north at 23.15 E, so the placement is
exact at the north-west corner and off by up to a few hundred metres at the far
edges. The east edge of the high-probability area follows the Struma valley
(river and E79), where land cover is mostly non-forest. Exact placement needs
`bounds` or a reprojected overlay (WIL-34, T-018).
