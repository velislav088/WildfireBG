# ADR-0023: May the app show approximate minutes for a simulation step?

- **Status:** Accepted on 16 November 2026 (option B). Applied by T-090.
- **Date:** 2026-11-13
- **Deciders:** velislav088 (chose option B on 16 November 2026). Prepared by Claude Code under the
  delegation of 12 November.
- **Amends:** ADR-0021, the "Unit" clause only. Replacement text: "Unit: simulation steps. A step
  has no calibrated duration; the web app may show an approximate time next to the step under
  ADR-0023."
- **Related:** `docs/model/plausibility.md`, `docs/model/spread-model.md`, `docs/model/validation.md`,
  `docs/api.md` and ADR-0024 (the API stays in steps), T-040, T-053, T-060, T-090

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
  is quoted. If one step lasted 12 s, the model's own forest spread would be 2.7 to 4.5 km/h. No source in
  this project says whether that is fast or slow for forest; it is the model's number restated, not
  evidence in either direction.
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

## Decision

Accepted on 16 November 2026: the maintainer chose **B** in the planning session of that day ("do what
you think is best ... and I approve them"). The terms are these.

1. **One scale: 12 seconds per step.** It is the median of the three windy grass durations (12.0, 14.1
   and 10.3 s), rounded to whole seconds (`scripts/data/time_scale.py`). The mean is 12.1 s and the
   geometric mean 12.0 s, so the choice of summary does not matter.
2. **It is stored once,** as `time_step_s: 12` in `config/spread_model.yaml`. The schema does not change
   and no formula reads the value (`sim/src/config.cpp` only checks that it is positive). Changing a
   parameter value still follows the model's rules (`agents/shared/do-not-touch.md`): the model version
   moves to the next provisional version, `docs/model/spread-model.md` gets a row in its parameter
   history, and the engine test `Config.InvalidConfigsAreExitTwo`, which matches the literal
   `time_step_s: 60`, is updated.
3. **Engine results do not change.** Checked in the review of this ADR: with 60 and with 12, the reference
   run writes the same `burn_probability.tif` (SHA-256 `265682ee...`) and the same
   `arrival_time_mean.tif` (`079f5721...`). `run_manifest.json` differs only in `config_sha256` and the
   model version. The existing test `FixtureLandscape.RunsEndToEndWithFixtureRequest` pins both rasters
   and must pass unchanged.
4. **The API and the engine stay in steps.** `docs/api.md` (ADR-0024) says: "Unit: simulation steps, not
   a duration. A client that shows a time must show it as approximate and next to the step, as ADR-0023
   sets out." Only the web app converts.
5. **One function in the web app** (`formatMoment`, T-053) turns a step into text, and nothing else
   converts steps to time. It reads the scale from one constant. A unit test reads
   `config/spread_model.yaml` and fails if the constant differs from `time_step_s`.
6. **Exact display rules for `formatMoment`.** Let `s` be the step (a mean arrival step may be a
   fraction) and `t = s * 12` seconds.
   - The step is shown as a whole number, rounded half up: "step 120 of 400" / "стъпка 120 от 400".
   - The time is computed from the exact `s`, then `m = round(t / 60)` whole minutes.
   - If `t < 60` s, show "< 1 min" / "< 1 мин".
   - Else if `m < 90`, show "≈ m min" / "≈ m мин". The switch is decided on the rounded `m`, so 449
     steps (89.8 min) gives `m = 90` and is shown in hours.
   - Else show hours with one decimal, `round(t / 3600, 1)`: "≈ 1.5 h" / "≈ 1,5 ч". Numbers are formatted
     for the interface language (decimal comma in Bulgarian).
   - The time never appears without the step next to it, and never to the second.
7. **One sentence of basis**, near the slider, in the report and in the Q&A:
   - English: *"The time scale is a rough estimate from one grass-fire model at wind of 3 to 12 m/s, good
     to about a factor of two. Forest has not been checked; for Kresna Gorge it is far too short, because
     the real fire lasted days."*
   - Bulgarian (ADR-0020; the maintainer approves the wording in M-10): *"Времевата скала е груба оценка
     по един модел за пожари в тревна растителност при вятър от 3 до 12 m/s и е вярна приблизително до
     два пъти. За гори не е проверена; за Кресненското дефиле е далеч твърде кратка, защото истинският
     пожар продължи дни."*
8. **Never presented as a forecast.** No sentence says when a real fire would reach a place. The
   "typical arrival over many simulations" label of T-053 stays.
9. **The answer to "how do you know it is 12 seconds?"** From the grass model of Cheney, Gould and
   Catchpole (1998) at wind of 3 to 12 m/s: at 12 s per step the model's head-fire speed differs from the
   published one by 0, +18 and -14 % at 3, 6 and 12 m/s. That holds for the weather chosen in
   `plausibility.md` (30 °C, 30 % humidity), on flat ground and 30 m cells; under other weather the
   implied step runs from about 8 to 25 s, so the scale is good to about a factor of two. It does not
   hold in calm air (340 s) and is not verified for shrub or forest. The model's parameters are
   provisional.

### How it is applied

This ADR is the decision. Applying it is task T-090 (docs lane), which changes, in one pull request:
`config/spread_model.yaml` (the value, its comment, the model version), `sim/tests/test_inputs.cpp`,
`docs/model/spread-model.md` (the step rule and the parameter history), `docs/model/plausibility.md`,
`docs/model/validation.md`, `docs/engine-interface.md` (the unit sentence, in the words of point 4),
`sim/README.md`, `agents/shared/glossary.md`, `docs/report/report.md` and `docs/report/appendix.md`,
`docs/report/bg/report.md` and `docs/report/bg/numbers.md`, `docs/presentation/qa.md` (question 9 and the
plausibility answer), `docs/presentation/outline.md`, `docs/presentation/real-vs-simplified.md`,
`docs/demo.md`, and the regenerated `docs/model/plausibility-results.json` (13 lines change, because
`scripts/data/plausibility.py` records `time_step_s`; the implied durations do not). It also adds
`scripts/data/test_time_scale.py` to CI. The web side is T-053. The sentences that call 60 s "nominal"
are rewritten to say that the earlier nominal value was 60 s.

## Consequences

- The jury sees minutes and the maintainer's request is met. The price is a claim that has to be
  defended: it holds for grass in moderate wind and not beyond.
- **The Kresna demo will say about 80 minutes for a fire that really lasted five to six days,** about a
  hundred times longer. The sentence of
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
