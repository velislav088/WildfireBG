# Run a simulation

The user picks a landscape, clicks an ignition point on the map, sets the wind and the
simulated time, and runs the simulation. When it succeeds, the map shows a burn-probability
overlay with a legend, an opacity slider and a "Spread over time" player, and the panel
summarises the run.

## Sub-features

- `run-ignition` chooses an ignition point by clicking the map. The panel shows its coordinates.
- `run-wind` sets the wind speed (m/s) and the direction it blows toward (degrees), by field,
  by the eight "Direction presets" buttons, or once from Open-Meteo with **Use the current wind here**.
- `run-duration` sets hours and minutes. More than the cap disables Run, and over 1,000 steps shows a long-run note.
- `run-submit` runs the simulation and shows the status from queued to Succeeded, with the run id.
- `run-overlay` shows the overlay, legend and opacity slider.
- `run-time` plays the arrival over time with the "Moment in the run" slider.
- `run-refused` shows a translated alert when the cell cannot burn or lies outside the landscape.

## How to get to it (user POV)

- Home page: **Open the map**, then use the side panel.
- Go to `/map` directly.
- **Ctrl+Enter** runs the simulation from the panel, as the Run button's shortcut hint shows.
- The command menu on the map (**Ctrl+K**, or the button "Open the command menu"):
  "Set the wind speed", "Set the wind direction", "Set the simulated time", "Simulation".

## Driving it with Playwright

Preconditions:

- The baseline in `README.md` holds.
- The landscape select shows `synthetic-01`.

- **Whole journey, scripted.** Run `node .claude/skills/verify-wildfirebg/scripts/drive-run.mjs`
  (add `--locale bg`, `--speed`, `--toward` or `--hours`). It exits 0 with `PASS: run <id>`
  and writes the screenshots, `summary.json`, `run.json` and `burn_probability.tif`.
- **Ignition.** Click `getByRole('application', { name: map.label })`. A line starting with
  the prefix of `controls.coordinates` ("Ignition: ") shows the coordinates.
- **Wind and time.** Fill `getByLabel(controls.speed)`, `getByLabel(controls.direction)`,
  `getByLabel(controls.hours, { exact: true })` and `getByLabel(controls.minutes, { exact: true })`.
  For 12 h 1 min, both time fields get `aria-invalid="true"` and Run is disabled.
- **Run.** Click `getByRole('button', { name: controls.run })`. `POST /v1/runs` answers 202.
  `status.succeeded` ("Succeeded") appears within seconds on the CPU for a 1 h run.
- **Result.** `.probability-image` is visible, along with `getByRole('img', { name: overlay.legend })`
  and `getByRole('slider', { name: overlay.opacity })`. The status line reads `Run <id without run_>`.
- **Second view.** `GET /v1/runs/{id}` has `state: succeeded` and the `request` the form
  sent. `GET /v1/runs/{id}/burn_probability.tif` starts with `II*\0`.
- **Refused cell.** Click a cell that cannot burn. `POST /v1/runs` answers 422, and
  `getByRole('alert')` has the text of `errors.ignition_not_burnable`. No overlay appears.

## Gotchas

- **Use the current wind here** calls Open-Meteo, an external service. Do not use it in a
  proof that must be repeatable. Set the fields instead.
- The map does not open centred on the tile. Its centre (about 41.909°, 24.611°) is inside
  `synthetic-01`, but not every cell burns, so `drive-run.mjs` tries offsets around it.
- The page shows the run id without the `run_` prefix. An exact match on the API id fails.
- A `synthetic-01` run at 6 m/s reports `time_basis: calibrated-0.4`, `time_step_s: 6` and
  `outside_calibrated_domain: false`. Wind below 2 or above 12 m/s sets the flag and shows the
  "Outside the calibrated range" note.
- The default 1 h is 600 steps here (6 s per step on 30 m cells). Over 1,000 steps (1 h 40 min) the API
  needs a live GPU worker and answers 503 without one, so `--hours 2` fails on this CPU-only stack.
- Outputs are stored in PostgreSQL (ADR-0019). `runs/local-demo/outputs/<id>/` holds only the
  engine log and request, so do not look for the raster there.
