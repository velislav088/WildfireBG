# T-085: scripted demo videos, 3, 5 and 10 minutes (30 November 2026)

Docs lane, Claude Code. WIL-127.

## What exists

- `docs/presentation/demo-storyboard.json`: the storyboard, one entry per shot, with the Bulgarian caption
  and the seconds on screen in each version. The captions use only terms and numbers of the report
  ("не е прогноза", "слабо съвпадение, не валидиране", 9,8 до 13,4 пъти, 15 от 15, 2 175,6 ха, 0,00 и 0,11).
- `docs/presentation/demo-videos.md`: the shot list, generated from the storyboard
  (`node scripts/docs/record_demo.mjs --shotlist`).
- `scripts/docs/record_demo.mjs`: plays the storyboard against the running local stack in headless Chromium
  at 1920 × 1080 (a visible cursor and click ripples are injected, because Playwright's video has no
  cursor), writes an `.srt` and an `.ass`, and encodes `demo-<n>min.mp4` with the captions burned in
  (ffmpeg with libass, Segoe UI Semibold). `--reencode` rebuilds the mp4 from an existing recording.
- Output in `dist-docs/demo-videos/` (git-ignored): `demo-3min.mp4`, `demo-5min.mp4`, `demo-10min.mp4`,
  each with its `.srt`.

## How to record again

1. Start the stack with the CUDA engine so the runs show a GPU: `.env` with `PG_BIN`,
   `WILDFIRE_ENGINE_DEVICE=auto` and `WILDFIRE_ENGINE_BIN` pointing at `sim/build-cuda/wildfire-sim.exe`
   (CUDA 13.5, `-DCMAKE_CUDA_ARCHITECTURES=120`); `./scripts/dev/demo.ps1 start`; both Kresna and synthetic
   landscapes must be listed (Kresna rasters are not in git: copy `elevation.tif` and `fuel.tif`).
2. `node scripts/docs/record_demo.mjs --version 3` (and `5`, `10`). The recording takes as long as the video.
3. Needs internet for the OpenStreetMap background. Each version submits two to four runs; the local rate
   limit is 30 per hour.

## Not done, needs the maintainer

- Approval of the three videos and their captions (M-11, WIL-55). The videos are not in the shared Drive
  folder: that folder is what the jury sees, so copying them in is his decision.
- No voice, as the brief says; he may add one.
- The videos show the app on the local stack, not the public site (there is no public address yet). If the
  public address is up before the defence, record again against it with `--base <url>`.

## Known limits of the recordings

- The recorder's cursor and ripple are an overlay, not the real pointer.
- The time slider shows "≈ 80 мин" for Kresna, as the app does; the caption says the time is a rough
  estimate, not a forecast, and the app's own note says it is far too short for the real 2017 fire.
- Captions are timed from the recorder's clock; the recorded and planned lengths agree within a second.
