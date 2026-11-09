# Prototype demo evidence (M-07)

## Five-minute walkthrough (CPU, synthetic and Kresna)

A self-guided check of the end-to-end CPU run. It needs nothing beyond
[the runbook](../runbook.md#run-the-demo-locally) prerequisites and, for steps 6 and 7, the
built Kresna tile. The coordinates below were checked against each tile's `fuel.tif`. You cannot
click an exact coordinate, so aim close to it: the app shows the coordinates of your click.

1. **Start (about 1 min).** In PowerShell from the repository root:
   `./scripts/dev/demo.ps1 start`, then `./scripts/dev/demo.ps1 status`. Expect `status: ok`,
   `database: ok` and engine `0.2.0`. Open the printed web address.
2. **Synthetic, east wind.** Landscape "Synthetic hills". Click near 41.90787 N, 24.67873 E
   (grass, fuel class 1, near the middle). Set **Wind speed** to 6 and **Wind toward** to 90.
   Click **Run simulation**.
   *Expect:* the status shows Running, then a 512 × 512 overlay in about 8 to 14 s (the first
   run after start is slowest). The overlay has a visible gradient, highest at the ignition, and
   is stretched to the east.
3. **Wind 0.** Same point, speed 0. *Expect:* a rounder shape, with no clear direction; any
   asymmetry comes from fuel and slope.
4. **Another direction.** Speed 6, toward 0 (north). *Expect:* the shape now stretches north.
5. **Errors on the synthetic tile.**
   - Click well outside the tile (for example far to the west of it) and run. *Expect* "Choose an
     ignition point inside the landscape.", shown before any run is queued.
   - Click near 41.89841 N, 24.61157 E, the middle of a non-burnable patch (fuel class 0), and
     run. *Expect* "This cell cannot burn. Choose another ignition point."
6. **Kresna.** Choose "Kresna Gorge" in the Landscape menu; the map recentres. Click near
   41.80225 N, 23.15231 E (forest, fuel class 3), wind 6 toward 225, run.
   *Expect:* an overlay in about 8.5 s on the CPU (recorded run b below). The east edge of the
   high-probability area follows the Struma valley.
7. **Kresna non-burnable.** Click near 41.84413 N, 23.12577 E (fuel class 0) and run.
   *Expect* the "cannot burn" message.
8. **Note what felt wrong, slow or confusing.** Each item becomes a Linear issue.
9. **Stop:** `./scripts/dev/demo.ps1 stop`.

If a step does not match, compare with the recorded runs and screenshots below.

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

**CUDA (at the time of these runs):** not supported by the adapter on `main` at `32b1be8`. The run
used the CPU. Device selection was added afterwards by WIL-29 (T-019); see below.

## Device selection (WIL-29)

Recorded on 9 November 2026 on the same laptop, from the WIL-29 branch, with the same Kresna
scenario as b (forest ignition, 500 members, 6 m/s toward 225°). `WILDFIRE_ENGINE_DEVICE` and
`WILDFIRE_ENGINE_BIN` were set in `.env`, and the stack was restarted for each row. Raw
records: [`runs-device.json`](runs-device.json).

| Policy | Engine build | Run id | Device reported | Wall time | Engine time | Result |
|---|---|---|---|---|---|---|
| `cuda` | CUDA | `run_708665c55e814f6588a2738172db04e5` | `cuda:NVIDIA GeForce RTX 5050 Laptop GPU` | 4.4 s | 1.26 s | overlay rendered |
| `auto` | CUDA | `run_82d5f49921b04c93bbdf6dea449903fb` | `cuda:NVIDIA GeForce RTX 5050 Laptop GPU` | 4.4 s | 1.21 s | overlay rendered |
| `auto` | CPU only | `run_decd9bb641af4a6283a8a9d32454f038` | `cpu` | 8.5 s | 7.37 s | overlay rendered; worker logged `engine_cpu_fallback` |
| `cpu` | CUDA | `run_5e54c32cf10c4e439671d9b7ac74a5d7` | `cpu` | 8.5 s | 6.95 s | overlay rendered |
| `cuda` | CPU only | `run_7fbe43d8ad494d93861ebb409c59d3fa` | omitted | n/a | n/a | failed, `engine_error`, no fallback |

Health reported the configured policy (`engine_device`) in every case. On this tile the GPU
engine is about 5.5 times faster than the CPU engine (1.26 s against 6.95 s, same build).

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
