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

In: CPU and CUDA engine, job API with workers on several machines, map web app (English and
Bulgarian UI), one synthetic landscape and the Kresna tile, a public deployment, a comparison
with the 2017 Kresna fire, the report and brochure in Bulgarian, a demo video, and the spread
animation if it meets its date gates (`docs/plan.md`).

Out: live weather, historical wind, spotting, crown fire, Rothermel or FARSITE integration,
per-cell moisture, accounts, other regions.

## Constraints

- Solo maintainer, 6–10 hours a day, until the tournament on 4 December 2026.
- Feature freeze on 1 December 2026.
- The public site runs on one VM in an EU region with a CPU worker. GPU workers run on the
  maintainer's laptop (RTX 5050) and homelab (GTX 1660) and join over a private tailnet
  (ADR-0018, ADR-0019). Either GPU machine may be off; work that needs one says so in its issue.
- English repository. The UI supports English and Bulgarian (ADR-0005). The report (at most
  5 A4 pages) and the brochure for the jury are written in Bulgarian (ADR-0020).
- No test accounts are needed: the application has no accounts.
- GPL-3.0-or-later code (ADR-0002).

## Key documents

`docs/plan.md`, `docs/architecture.md`, `docs/engine-interface.md`, `docs/api.md`,
`docs/model/spread-model.md`, `docs/data/sources.md`, and `docs/decisions/`.
