# Demo scenarios and offline fallback (T-027)

The defence demo can run on the public site (<https://homelab.tail2580a5.ts.net>, workers on three
machines) or on the maintainer's laptop from the local stack (T-017), so a bad network or an
unreachable home server does not stop it. Everything here uses the Kresna tile unless said otherwise.
Measured numbers come from [`docs/demo/README.md`](demo/README.md) and from the engine runs
described under scenario 3. Anything not measured yet is
marked **to record at rehearsal**, and must be filled in before the demo.

## Start the stack (one command)

Prerequisites, `.env` and the optional Kresna build are in
[the runbook](runbook.md#run-the-demo-locally). Once they are done:

```powershell
# Kresna tile: build once, about 45 MB of downloads, then it works offline.
api/.venv/Scripts/python scripts/data/make_bulgaria_landscape.py --tile kresna --out data/landscapes/kresna
./scripts/dev/demo.ps1 start      # Linux and macOS: ./scripts/dev/demo.sh start
./scripts/dev/demo.ps1 status     # expect status ok, database ok, landscapes synthetic-01 and kresna
```

`start` mounts `data/landscapes` automatically, so "Kresna Gorge" appears in the Landscape menu.
Open the printed web address. Stop with `./scripts/dev/demo.ps1 stop`.

## Before the demo (checklist)

1. Run `status` and check that the Landscape menu lists Kresna Gorge.
2. Run scenario 1 once to warm up. The first run after start is slower (see the timings below).
3. Check the engine device in the result summary. On the demo laptop it should be the GPU
   (`cuda:NVIDIA GeForce RTX 5050 Laptop GPU`). If it says `cpu`, the demo still works, only
   slower (about 7 s instead of about 1.3 s on this tile).
4. Map background tiles need the network. Without it the overlay and result still render on a
   blank map. Keep the screenshots in `docs/demo/screenshots/` as a second fallback.

## Scenario 1: ignition

**Question it answers:** where the fire starts changes the outcome.

| Step | Input |
|---|---|
| Landscape | Kresna Gorge |
| Ignition | Forest near the tile centre, 41.80225 N, 23.15231 E (fuel class 3) |
| Wind | 6 m/s toward 225° (the default) |
| Ensemble | 500 members, the default simulated time of 1 h (600 steps on this 30 m tile) |

**Expected result (recorded with 400 steps under an earlier model, run
`run_735b542547d9461e977e184c955af621`):** a 512 × 512 overlay
renders in about 8.5 s on the CPU and about 4.4 s on the GPU. Probability is highest at the
ignition and falls off with distance. The east edge of the high-probability area follows the
Struma valley, where land cover is mostly non-forest. See the "Known limit" note in
`docs/demo/README.md` about overlay placement.

**Contrast run:** repeat with a grass point on the synthetic tile (fuel class 1,
41.90787 N, 24.67873 E, run `run_62208f26326f4a36b04ad49b211cdf79`) or, on Kresna, move the
ignition to a clearly different fuel patch. **To record at rehearsal:** the exact second Kresna
point and its screenshot.

**Error case worth showing:** an ignition outside the tile (42.38251 N, 22.03033 E) is rejected
before queueing with "Choose an ignition point inside the landscape."

## Scenario 2: wind

**Question it answers:** wind speed and direction steer the spread.

| Step | Input |
|---|---|
| Landscape and ignition | As scenario 1 |
| Wind A (baseline) | 6 m/s toward 225° |
| Wind B | 12 m/s toward 90° (east) |

**Expected look (measured, see below):** with the same ignition, the burned area stretches
toward the wind and grows under the stronger wind.

| Wind | Expected burned area | Area with p ≥ 0.5 | Probability centroid moves |
|---|---|---|---|
| A: 6 m/s toward 225° | 2,942 ha | 3,058 ha | 2.0 km toward 244° |
| B: 12 m/s toward 90° | 3,379 ha | 3,629 ha | 2.3 km toward 81° |

The centroid follows the wind within about 20°; the rest is terrain and fuel. Keep speed at or
below 30 m/s, the API limit.

## Scenario 3: duration

**Question it answers:** how far the fire gets in a shorter or longer time.

In the app, set the **Simulated time** under the wind fields, in hours and minutes (ADR-0029). The
default is 1 h. With model 0.4-calibrated a step lasts 0.2 s per metre of cell, so 6 s on the 30 m
Kresna tile, and 1 h is 600 steps; the note under the fields gives the step count for the chosen
time. Run the same ignition and wind three times, for example for 30 min, 1 h and 2 h, and compare
how far the overlay reaches. The longest run is 12 h (7,200 steps on 30 m cells). A run over 1,000
steps (more than 100 min on 30 m cells) goes only to a GPU worker, and the app says so under the
fields. Long runs take much longer on the CPU (about 215 s for 1,000 steps at the strongest wind,
`docs/runbook.md`), so run them on a GPU worker during the demo or show them from a screenshot.

The same runs can be made against the API, with `horizon_min` (minutes) or `max_steps`:

```powershell
# Adjust the port if .env changed it. Replace horizon_min to compare 30, 60 and 120.
$body = @{
  landscape_id = 'kresna'
  ignition     = @{ lat = 41.80225; lon = 23.15231 }
  wind         = @{ speed_ms = 6; toward_deg = 225 }
  ensemble_size = 500
  horizon_min  = 60
} | ConvertTo-Json -Depth 4
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/v1/runs -ContentType 'application/json' -Body $body
```

### Measured durations

**Recorded under model 0.2-provisional, not yet remeasured with 0.4-calibrated:** wind 6 m/s toward
225°, same ignition. The step counts were the app's three lengths then.

| `max_steps` | Expected burned area | Area with p ≥ 0.5 | Engine time (CPU) |
|---|---|---|---|
| 100 | 169 ha | 169 ha | 0.6 s |
| 400 (then the app default) | 2,942 ha | 3,058 ha | 10.6 s |
| 1000 (then the API limit) | 12,279 ha | 13,296 ha | 50.6 s |

The 1000-step run covers about half of the 23,593 ha tile and takes about 50 s on the CPU, so
run it on the GPU during the demo or show it from a screenshot.

### How these numbers were measured

Engine 0.2.0 (`wildfire-sim run --device cpu`, the GPU was not visible from the recording
shell), Kresna tile, ignition cell row 247, column 262 (41.80225 N, 23.15231 E, fuel class 3),
500 members, seed 42, on 9 November 2026. Expected burned area is the sum of burn probability
times the cell area (0.09 ha). The centroid is the probability-weighted centre, measured from
the ignition cell. The API picks its own seed, so a run in the app gives slightly different
numbers. Engine times are from `run_manifest.json` on a loaded laptop. The recorded app runs
in `docs/demo/README.md` were faster (about 7 s for 400 steps).

## Scenario 4: watch the fire grow

**Question it answers:** how large is the fire after a given time, and does it calm down?

After a run, the sheet shows **Spread over time** above the legend. The slider starts at the end of
the run, where the picture equals the usual result. Press **Play**: the overlay grows from the
ignition cell over about ten seconds, whatever the run's length. Drag the slider to stop at a
moment. The text gives the step and, next to it, an approximate time ("step 120 of 600, ≈ 12 min"
for the default 1 h on 30 m cells; the sentence under the chart says how rough it is). Two numbers
follow: the expected burned area so far, and the area added in the last tenth of the run. The small
chart shows the whole growth curve.

The two examples below were measured on 17 November under model 0.3-provisional, with runs of
400 steps of about 12 s; they have not been remeasured with 0.4-calibrated.

- **Kresna, 6 m/s toward 225°, 400 steps (measured on 17 November):** about 2,840 ha at the last
  step, 124 ha at step 100 and 190 ha at step 120. The fire is still growing at step 400, so the curve
  has not flattened: say so, and show that at the last step the picture is the usual result.
- **Synthetic tile, wind 0, 400 steps:** about 1,760 ha, and 231 ha were still added in the last
  tenth of the run, so this one has not flattened either. A curve flattens when the fire has burned out
  or has no burnable land left; the answer to "does it keep growing?" is then the added area falling
  to 0. Within 400 steps these two examples keep growing, because a step is about 12 seconds.
- **Start the fire near the middle of the dashed rectangle.** The landscape ends at the rectangle,
  so a start near its western edge with wind toward 225° runs into the edge within the run, and the
  overlay looks cut off (checked on 29 November).
- The picture is the **typical arrival over many simulations**, not one fire. It never says when a
  real fire would reach a place.
- From the keyboard: the slider takes the arrow keys, Play and Pause take Space or Enter. With
  reduced motion nothing plays by itself.
- Older runs, or an engine without the arrival-time raster, show the static result as before.

## Scenario 5: the cluster and the current wind

**Question it answers:** which machine computed my run, and can the wind be filled in from real
weather?

- After a run, the line under the result says when it was computed, on which worker and device and in
  how long; the list below it keeps the last five runs of the session. Choosing one redraws its overlay.
- Open `/cluster` (a link on the home page and in the command menu, Ctrl+K). It shows the completed
  simulations, the simulated fires and the queue length, one card per machine (Homelab CPU, Homelab
  GTX 1660, Laptop RTX 5050) with its state and median time. Under the totals a line says how many of
  the finished simulations the listed machines did and how many earlier or unnamed workers did. The
  live medians are not ranked (machines get simulations of different sizes, T-094); the comparison
  section quotes the measured 9.8 to 13.4 times speed-up instead. The page refreshes every five
  seconds. A machine that is switched off shows as offline; the others keep serving the queue.
- On the map, the wind compass sets the direction (arrow keys, eight presets). **Use the current wind
  here** reads the current wind at the ignition point from Open-Meteo (CC BY 4.0) and fills both fields;
  it needs the network, changes nothing if the request fails, and the number can be edited afterwards.

## Offline and failure fallbacks

| Problem | What to do |
|---|---|
| No network | The stack is local, so runs still work. Map tiles may be blank, and "Use the current wind here" does not work: type the wind. Use the screenshots in `docs/demo/screenshots/` if the map matters. |
| Public site unreachable | Check `/v1/health` on the public address; if it fails, start the local stack as above. The local stack needs nothing from the home server. |
| Laptop was asleep | Run `status`. If it is not healthy, `stop`, then `start`. Data is kept with `stop -KeepData`. |
| GPU missing or busy | Set `WILDFIRE_ENGINE_DEVICE=auto` so the worker falls back to the CPU, or `cpu` to force it. The result is the same, only slower. |
| A run fails | Show the translated error message, then run a smaller ensemble through the API, or show a recorded run from `docs/demo/runs.json`. |
| Ports taken | Set alternate ports in `.env` as in the runbook, then restart. |

## Decisions for the maintainer

- **Rehearsal screenshots:** the second ignition point of scenario 1 and the screenshots of
  scenarios 2 and 3 still need one session with the app.
