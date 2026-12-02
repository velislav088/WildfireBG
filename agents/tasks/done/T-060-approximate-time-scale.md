# T-060: Approximate time scale: what a simulation step means in minutes

- **Status:** Done (#138)
- **Owner:** agent:claude
- **Sprint:** 1
- **Depends on:** none. T-053 reads its outcome through one function and does not wait for it
- **Linear issue:** WIL-100
- **Related ADRs:** ADR-0021 (its "unit" clause is what this task may amend), ADR-0008
- **Branch:** `docs/T-060-approximate-time-scale`

Written on 12 November 2026. The maintainer wants the demo to say "10 minutes in, the fire is
this large; at twenty minutes it is bigger". Today the model counts in steps, and its documents
say that a step has no calibrated duration and must not be shown as clock time.

## Goal

An ADR, approved by the maintainer, that decides whether and how the app may show
**approximate** minutes for a moment of the simulation, on what evidence, and with which words.
The maintainer has to explain the demo to a jury, and a step count means nothing to them. He
also has to be able to answer "how do you know it is 10 minutes?" truthfully.

## What is known

- `docs/model/plausibility.md` compared the model with one published grass-fire model (Cheney,
  Gould and Catchpole 1998). For grass in wind of 3 to 12 m/s, one step corresponds to about 10
  to 14 seconds. In calm air the fit is poor (about 340 s). For shrub and forest no verified
  published rate was found.
- The Kresna tile is mostly forest. Against the real fire of 2017 the model's burned area is far
  too large for a short duration (`docs/model/validation.md`).
- `time_step_s: 60` in `config/spread_model.yaml` is nominal. The engine reads and checks it,
  and no formula uses it.

## Scope

**In scope**

- A new ADR (take the next free number) that amends the "unit" clause of ADR-0021.
- `docs/model/spread-model.md` and `docs/model/plausibility.md`: the section that states the
  scale and its limits. `docs/engine-interface.md` and `docs/api.md` only if the ADR changes
  their wording, and then with exactly the ADR's text.
- `config/spread_model.yaml`: the value of `time_step_s`, only if the ADR says so. The schema
  does not change.
- `docs/report/report.md` and the Bulgarian report with its `numbers.md`; `docs/presentation/qa.md`
  (one question and its answer) and the real-versus-simplified sheet.
- `scripts/data/`: a script or an option that reproduces the numbers the ADR quotes.

**Out of scope**

- Any change to the spread rule or its probabilities. Fitting the model to a fire.
- `web/` and `api/`. T-053 shows the scale through `formatMoment`; the scale reaches the browser
  as one constant in a later, small change that T-053 or its follow-up makes.
- A different scale per fuel or per wind speed.

## Acceptance criteria

- [ ] The ADR states one scale in seconds per step with the measurements it rests on, **or** states that no honest scale exists and that the app stays in steps. Either outcome completes this task.
- [ ] If a scale is proposed, the ADR fixes the words: time is always shown with "≈" and next to the step count; one sentence in the app says what the scale rests on (one published grass model, moderate wind) and that forest is not verified; the report and the Q&A say the same.
- [ ] Every number in the ADR is reproduced by a command it names. Nothing is quoted from memory, and no source is cited that was not read.
- [ ] The ADR says what the scale implies for the Kresna demo run (how many minutes 400 steps would be) and sets that against the real fire, in one honest paragraph.
- [ ] The engine's results do not change: the equivalence and determinism tests pass unchanged, and `burn_probability.tif` for the reference request is byte-identical before and after.
- [ ] The Bulgarian report builds and stays within 5 pages.
- [ ] **The maintainer approves the ADR on the pull request.** It is not merged under the agents' merge rule without that approval (`agents/README.md`, "Merging until 4 December", point 3).

## How to test

```
cmake --build sim/build --config Release && ctest --test-dir sim/build -C Release
python scripts/data/<the script the ADR names>
node scripts/docs/build_pdf.mjs report
bash scripts/check_commits.sh origin/main HEAD
```

A change to `config/` starts the GPU job on the laptop after the merge: check that the runner is
online first.

## Notes for the agent

- **Going in, the recommendation is to show approximate minutes.** The measurements decide. If
  the only defensible statement is "about 10 to 14 seconds per step for grass in moderate wind,
  unknown for forest", then say exactly that, and let the maintainer choose between approximate
  minutes with that sentence beside them and steps only.
- **Do not hide the Kresna mismatch.** A scale that makes the grass comparison look good makes
  the Kresna run look very fast. The jury may ask. The honest answer is in the report already:
  the model is educational, and its parameters are provisional.
- **One number, in one place.** If a scale is accepted it lives in `config/spread_model.yaml`
  (`time_step_s`), and everything else reads or quotes that value.
- This is a model statement, so the reviewer is the maintainer, not Codex.

## Done when

Definition of done holds, the ADR is approved or rejected by the maintainer on the pull request,
and the checkpoint says which, so that T-053 knows what `formatMoment` shows.
