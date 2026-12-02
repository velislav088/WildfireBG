# Checkpoint: 2026-11-13, claude, T-060 approximate time scale (ADR-0023)

- **Agent:** claude (model)
- **Session length:** part of the session that also did T-057, T-058 and T-046
- **Sprint:** 1
- **Branch(es):** `docs/T-060-approximate-time-scale`
- **PR(s):** the pull request that carries this file. **Waits for the maintainer's approval of the
  ADR.** Not merged.

## Done this session

- **ADR-0023** (status Proposed): may the app show approximate minutes for a simulation step? Three
  options (steps only; approximate minutes with the basis stated; minutes for grass only) and a
  proposal: option B, with one scale of **12 seconds per step**, stored once as `time_step_s`, always
  shown with "≈" next to the step count, with one sentence of basis.
- **`scripts/data/time_scale.py`** and its test: reads `docs/model/plausibility-results.json` and prints
  every number the ADR quotes. Six tests pass.
- Index and `scripts/data/README.md` updated.

## What the numbers say

- One published model, one fuel: for grass at wind of 3 to 12 m/s one step matches 10.3 to 14.1 s
  (median 12 s). In calm air it matches 340 s, which is not used. The nominal 60 s is four to six
  times too slow against this model.
- No verified source for shrub or forest. At 12 s per step the model's own forest speed would be 2.7 to
  4.5 km/h, which is fast; that is the model restated, not evidence.
- At 12 s per step the app's lengths are 20 minutes, 80 minutes and 3.3 hours.
- **Kresna:** the 400-step demo run would read about 80 minutes. The real fire lasted five to six days.
  The ADR says so plainly and puts a sentence of basis next to the number.

## Decisions made or changed

None taken. The ADR is a proposal. Applying it later is a small change: `time_step_s: 12` in the
config (no formula uses the value, so results stay byte-identical, to be shown by a test), the text in
`spread-model.md`, `plausibility.md`, the report (English first, then Bulgarian), `qa.md`, and
`formatMoment` in the web app (T-053).

## Contracts touched

- `docs/engine-interface.md`: none. `docs/api.md`: none.
- `config/spread_model.yaml`: **not changed**. Only if the ADR is accepted.
- ADR-0021: its "Unit" clause is amended only if the ADR is accepted.

## Tests and checks

- `python scripts/data/test_time_scale.py`: 6 passed. `python scripts/data/time_scale.py`: output in the ADR.
- `bash scripts/check_commits.sh origin/main HEAD`, `bash scripts/check_spdx.sh`, `git diff --check`: clean.
- A change under `scripts/data/` starts the GPU job on the laptop after a merge. Check that the runner
  is online first.

## Blockers and open questions

- **For the maintainer: approve A or B** in the ADR. My recommendation is B, because the jury cannot
  read "step 120", and the basis is stated. The cost is the Kresna run reading about 80 minutes.
  If you choose A, T-053 shows steps only and nothing else changes.

## Next three actions

1. [claude, api] [WIL-90 T-052] The arrival-time route, due 18 November (needs the maintainer's approval
   of its `docs/api.md` change).
2. [claude, web] [WIL-92 T-053] Watch the fire grow, after T-052 and the web PRs.
3. [maintainer] Approve ADR-0023, option A or B.

## Notes for the next session

- T-053 must not wait for this: it shows steps through `formatMoment` until the ADR is accepted.
