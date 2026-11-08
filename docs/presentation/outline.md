# Presentation outline (10–15 minutes)

Status: outline only. Fill in during Sprint 2 and 3.

1. Problem: why fire spread depends on wind and terrain, and who needs to see it.
2. Idea: an ensemble of stochastic spread simulations, shown as burn probability.
3. How it works: the model in one slide, with the formula from `docs/model/spread-model.md`.
4. Architecture: web, API, queue, worker, engine (`docs/architecture.md`).
5. GPU engine: CPU reference, CUDA kernel, equivalence check and measured speed-up.
6. Live demo: click, set wind, run, read the result.
7. Limits: provisional parameters, no validation yet, what is not modelled.
8. Validation plan: Kresna 2017 comparison, Jaccard overlap (if completed).
9. Process: agents, checkpoints, CI, and how the work was split.
10. Questions.
