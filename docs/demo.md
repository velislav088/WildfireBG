# Demo scenarios and offline fallback (T-027)

The demo runs on the maintainer's laptop from the local stack (T-017), so a bad network or a
sleeping laptop does not stop it. Everything here uses the Kresna tile unless said otherwise.
Measured numbers come from [`docs/demo/README.md`](demo/README.md). Anything not measured yet is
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
| Ensemble | 500 members, 400 steps (fixed by the app) |

**Expected result (recorded, run `run_735b542547d9461e977e184c955af621`):** a 512 × 512 overlay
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

**Expected look:** with the same ignition, the high-probability area is stretched downwind and
is larger under the stronger wind, and the direction of elongation follows the new bearing.
This is the model's documented behaviour, not a recorded result. **To record at rehearsal:**
run ids, screenshots of A and B side by side, and the engine times. Keep speed at or below
30 m/s, the API limit.

## Scenario 3: duration

**Question it answers:** how far the fire gets in a shorter or longer time.

The web app always sends `max_steps: 400`. There is no duration control in the interface, so
this scenario is run against the API, and the resulting run is then opened in the app at its
run address. Whether to add a duration control is a maintainer decision (see below).

```powershell
# Adjust the port if .env changed it. Replace max_steps to compare 100, 400 and 1000.
$body = @{
  landscape_id = 'kresna'
  ignition     = @{ lat = 41.80225; lon = 23.15231 }
  wind         = @{ speed_ms = 6; toward_deg = 225 }
  ensemble_size = 500
  max_steps    = 100
} | ConvertTo-Json -Depth 4
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/v1/runs -ContentType 'application/json' -Body $body
```

**Expected look:** `max_steps` 100 gives a visibly smaller burned area than 400, and 1000 is
larger or equal to 400. Burn probability at a cell should not decrease as `max_steps` grows.
This is an expectation from how the model works, not a recorded result. **To record at
rehearsal:** run ids for 100, 400 and 1000, the engine time of each, and screenshots. The API
limit is 1000.

## Offline and failure fallbacks

| Problem | What to do |
|---|---|
| No network | The stack is local, so runs still work. Map tiles may be blank. Use the screenshots in `docs/demo/screenshots/` if the map matters. |
| Laptop was asleep | Run `status`. If it is not healthy, `stop`, then `start`. Data is kept with `stop -KeepData`. |
| GPU missing or busy | Set `WILDFIRE_ENGINE_DEVICE=auto` so the worker falls back to the CPU, or `cpu` to force it. The result is the same, only slower. |
| A run fails | Show the translated error message, then run a smaller ensemble through the API, or show a recorded run from `docs/demo/runs.json`. |
| Ports taken | Set alternate ports in `.env` as in the runbook, then restart. |

## Decisions for the maintainer

- **Duration control:** the app has no way to change `max_steps`. Scenario 3 therefore runs
  through the API. A control in the app is a code change, and the freeze is 1 December (M-15).
  Without approval, scenario 3 stays API-driven.
- **Rehearsal numbers:** the **to record at rehearsal** items above need one laptop session.
