# ADR-0023: May the app show approximate minutes for a simulation step?

- **Status:** Proposed. Waits for the maintainer's approval on the pull request (T-060, WIL-100).
- **Date:** 2026-11-13
- **Deciders:** velislav088 (to decide). Prepared by Claude Code under the delegation of 12 November.
- **Amends (if accepted):** ADR-0021, the "Unit" clause only.
- **Related:** `docs/model/plausibility.md`, `docs/model/spread-model.md`, `docs/model/validation.md`,
  T-040, T-053 (WIL-92), T-060 (WIL-100)

## Context

The maintainer asked, on 12 November 2026, to see how the fire grows over time: "10 minutes in it
would be at size X, at twenty minutes bigger". The animation (T-053) can show the fire at any step. It
cannot say how long a step is.

Today the project says that **a step has no calibrated duration** (`spread-model.md`, "Step rule";
ADR-0021). `time_step_s: 60` in `config/spread_model.yaml` is read and validated, and **no formula uses
it**. The report and the Q&A repeat that a step count must not be presented as clock time.

What is known, all from the T-040 check (`plausibility.md`), reproduced by
`python scripts/data/time_scale.py`:

| Wind (m/s) | Step duration implied by the published grass model (s) |
|-----------:|--------------------------------------------------------|
| 3  | 12.0 |
| 6  | 14.1 |
| 12 | 10.3 |
| 0 (calm) | 340 (not used: the model spreads in calm air, the published model hardly does) |

- **One published model, one fuel.** Cheney, Gould and Catchpole (1998), head fire in natural
  Australian grassland, with temperature, humidity and curing that I chose. For wind of 3 m/s and
  more, one step corresponds to 10.3 to 14.1 s; the median is **12 s**. The nominal 60 s would make the
  model four to six times too slow against this grass model.
- **No source for shrub or forest.** The pages that would give their rates could not be read, so none
  is quoted. If one step lasted 12 s, the model's own forest spread would be 2.7 to 4.5 km/h, which is
  fast for forest. That is the model's number restated, not evidence in either direction.
- **The Kresna demo is mostly forest.** At 12 s per step, the 400-step demo run is **80 minutes**, and
  it burns about 2,942 ha (`docs/demo.md`). The real fire of August 2017 burned 2,175 ha over five to six
  days (`validation.md`). The model is not time-faithful for that fuel, and the comparison with that fire
  already scores 0.00 (`report.md`, section 6).
- At 12 s per step the app's lengths are: 100 steps = 20 min, 400 steps = 80 min, 1000 steps = 3.3 h.

The audience matters. The maintainer presents to a jury, and "step 120" means nothing to them. He must
also be able to answer "how do you know it is 10 minutes?" truthfully.

## Options

**A. Steps only.** The slider and the chart say "step 120 of 400". The report keeps its sentence. Nothing
can be challenged, but the jury has no scale and the maintainer's request is not met.

**B. Approximate minutes, with the basis stated** (proposed). Every moment is shown as the step count and
an approximate time with "≈": "step 120 of 400, ≈ 24 min". One sentence in the app and the report says
where the scale comes from and what it does not cover.

**C. Minutes for grass landscapes only.** Honest per fuel, but the app has no notion of "a grass
landscape": the synthetic tile mixes fuels and Kresna is mostly forest. It would need a rule per landscape
that nobody could verify. Rejected.

## Decision (proposed)

Adopt **B**, with these exact terms.

1. **One scale: 12 seconds per step.** It is the median of the windy grass durations, rounded to whole
   seconds (`scripts/data/time_scale.py`). It is stored once, as `time_step_s: 12` in
   `config/spread_model.yaml`, and everything else reads or quotes that value. The schema does not change.
   The value is not used by any formula, so the engine's results are byte-identical before and after: a
   test compares `burn_probability.tif` and `arrival_time_mean.tif` for the reference request.
2. **Time is always approximate and always next to the step.** "≈" before every time. The step count is
   never dropped. No time is shown to the second: whole minutes below 90 minutes, then hours with one
   decimal ("≈ 3.3 h").
3. **One sentence of basis**, near the slider and in the report: *"The time scale is a rough estimate from
   one grass-fire model in moderate wind. Forest has not been checked, so for Kresna Gorge it is likely
   too short."* The Bulgarian text follows ADR-0020 and is written when this is approved.
4. **Never presented as a forecast.** No sentence says when a real fire would reach a place. The existing
   "typical arrival over many simulations" label of T-053 stays.
5. **The report and the Q&A say the same.** The answer to "how do you know it is 12 seconds?" is: from the
   grass model of Cheney, Gould and Catchpole, at wind of 3 to 12 m/s, within about 40 %; not for calm air;
   not verified for forest; the model's parameters are provisional (`plausibility.md`).
6. **One function in the web app** (`formatMoment`, T-053) turns a step into text. Nothing else converts
   steps to time.

If the maintainer prefers **A**, nothing in this ADR is applied: the file stays as it is, the
`time_step_s: 60` comment in the config is kept, and `formatMoment` shows steps only.

## Consequences

- The jury sees minutes and the maintainer's request is met. The price is a claim that has to be
  defended: it holds for grass in moderate wind and not beyond.
- **The Kresna demo will say about 80 minutes for a fire that really lasted days.** The sentence of
  basis says why, but a careful juror may still ask. The honest answer is already in the report: the model
  is educational, its numbers are provisional, and the 2017 comparison is a poor match.
- If the model's speed is ever calibrated (a calibrated step, or a fuel-specific one), the scale changes in
  one place and the ADR is replaced.
- The calm-air disagreement (the model spreads in still air) stays; the scale does not hide it.
- Changing `config/` starts the GPU job on the laptop after the merge; the runner must be online.

## Alternatives considered

- **Keep the nominal 60 s.** It is four to six times off against the only published check, so it would
  make the displayed times wrong by a known factor.
- **A scale per fuel.** No published rate was verified for shrub or forest.
- **Fit the scale to the Kresna fire.** That would use the fire as a target, which the comparison forbids
  ("No parameter was changed to improve the score"), and the model's area does not match in the first place.
- **Show the time only in the report, never in the app.** Option A with one extra paragraph. Available if
  the maintainer wants the safest wording.

## How to reproduce every number

```
python scripts/data/test_time_scale.py
python scripts/data/time_scale.py
```

The second prints the table above from `docs/model/plausibility-results.json`. The results file is
reproduced by `scripts/data/plausibility.py` (command in `plausibility.md`).
