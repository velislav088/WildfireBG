# T-072: Kresna 2017: a fitted reconstruction, and the observed scar as data

- **Status:** In review (PR #148)
- **Owner:** agent:claude (docs lane; Codex reviews)
- **Sprint:** 2
- **Depends on:** T-011a, T-011b (the observed scar and the comparison), T-090 (time scale)
- **Linear issue:** WIL-109
- **Branch:** `feat/T-072-fitted-reconstruction`

## Goal

The honest result of Part 2 is a Jaccard index of 0.00 from one guessed ignition point. Add a second,
clearly separate result: how well the model can reproduce the 2017 scar when the ignition point, the
wind and the length are searched for. It is also a large computation done on the GPUs.

## Scope

- `scripts/data/fit_kresna.py`: search over ignition cells in and around the observed scar, wind
  direction, wind speed and number of steps, on the GPU. Record every run. Report the best Jaccard
  index and the spread of the best results.
- `docs/model/validation.md` gets "Part 3: fitted reconstruction", dated. It says plainly that this is
  fitting after seeing the data and is not validation. Parts 1 and 2 are not edited.
- Export the observed scar as a small simplified GeoJSON for the web app (T-073), with its attribution.
- The numbers go to the English report first, then to the method page (T-067), the documentation
  (T-081) and the deck (T-083).
- The model and `config/spread_model.yaml` do not change.

## Acceptance criteria

- [ ] The search is reproducible with one command and a seed.
- [ ] The number of runs, the total GPU time and the best result are recorded.
- [ ] The text cannot be read as a validation claim. The other agent reviews it for that.

## Notes for the agent

If the best fitted Jaccard index is still near zero, report that as it is and explain why (two
separate scar components, a fire of six days, no suppression in the model). Do not tune model
parameters to improve it. A finite random search shows the best score it found, not the best score
possible; say so.
