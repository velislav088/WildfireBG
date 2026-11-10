# T-029: Sensitivity analysis of the spread model (optional)

- **Status:** Done (merged in #73, 9 November 2026)
- **Owner:** agent:claude
- **Sprint:** 2
- **Depends on:** none
- **Linear issue:** WIL-59
- **Related ADRs:** none
- **Branch:** `feat/T-029-sensitivity`

Written from Linear WIL-59. The acceptance criteria are the issue's, unchanged.

## Goal

Show how sensitive the burned area is to each parameter (base probability, moisture multiplier, wind
coefficient, slope coefficient), including the known threshold behaviour.

## Scope

**In scope**

- `sim/bench/sensitivity.py`: the sweep script.
- `docs/model/sensitivity.csv`, `docs/model/sensitivity.svg`, `docs/model/sensitivity.md`: results and
  their explanation.

**Out of scope**

- Any value in `config/spread_model.yaml`. Engine code. The report text (it may quote the result later).

## Acceptance criteria (WIL-59)

- [ ] A script sweeps each parameter over a stated range on the synthetic landscape and writes a CSV and
  one figure to `docs/model/`.
- [ ] The report can quote the result as "the model is most sensitive to X".
- [ ] Parameters in `config/spread_model.yaml` are not changed here.

## How to test

```
python scripts/data/make_synthetic_landscape.py --seed 7 --size 512 --out data/synthetic/synthetic-01
python sim/bench/sensitivity.py --engine <path to wildfire-sim> --jobs 8
git diff --exit-code config/spread_model.yaml
```

## Notes for the agent

Optional. Cut first if time is short. `fuel_moisture_fraction` multiplies every `base_ignition`, so
scaling it equals scaling all base probabilities together (`docs/model/spread-model.md`).
