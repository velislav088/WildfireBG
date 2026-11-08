# Project context

## What we are building

WildfireBG: a browser tool where a user clicks a point on a map of Bulgaria, sets the wind,
and sees where a fire is likely to spread. A GPU engine runs thousands of randomized spread
simulations and returns a burn-probability map.

## Who it is for

- Fire planners and trainees, as an educational decision-support aid.
- Public audience, for awareness of how wind and terrain shape spread.
- The tournament jury, who judge the project on explanation, depth, a working demo, and
  visible effort.

## What it is not

- Not an operational forecast. Every output is labelled as an unvalidated educational estimate.
- Not an AI product. No language model runs inside the simulation.
- Not an accounts system. There are no user logins in the MVP.

## Scope

In: CPU and CUDA engine, job API, map web app (English and Bulgarian UI), one synthetic
landscape, then a Bulgarian landscape, documentation, demo video, and validation if time allows.

Out: live weather, historical wind, spotting, crown fire, Rothermel or FARSITE integration,
per-cell moisture, accounts, other regions.

## Constraints

- Solo maintainer, 6–10 hours a day, until the tournament on 4 December 2026.
- Feature freeze on 1 December 2026.
- GPU worker runs on the maintainer's laptop during development (ADR-0010).
- English repository. The UI supports English and Bulgarian (ADR-0005).
- GPL-3.0-or-later code (ADR-0002).

## Key documents

`docs/plan.md`, `docs/architecture.md`, `docs/engine-interface.md`, `docs/api.md`,
`docs/model/spread-model.md`, `docs/data/sources.md`, and `docs/decisions/`.
