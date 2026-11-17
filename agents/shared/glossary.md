# Glossary

Use these terms exactly. They appear in code, docs and the presentation.

| Term | Meaning |
|------|---------|
| **Burn probability** | For a cell, the fraction of ensemble members in which the cell burned at least once. Range 0–1. |
| **Ensemble** | A set of independent simulations of the same ignition and conditions, each with its own random stream. |
| **Member** | One simulation within an ensemble. Indexed `k = 0 … N−1`. |
| **Ignition cell** | The cell where a simulated fire starts. Chosen by the user as a map point, then converted to row and column. |
| **Landscape** | The gridded inputs: elevation, fuel class, and manifest. |
| **Fuel class** | A code for vegetation type that sets ignition and burn duration. Defined in `config/spread_model.yaml`. |
| **Base ignition** | The per-step ignition probability for a fuel class before wind, slope and moisture. |
| **Burn steps** | How many simulation steps a burning cell stays alight. |
| **Wind "toward"** | The direction the wind blows toward, in degrees clockwise from north. Not the direction it comes from. |
| **Wind factor** | `exp(c_w · V · cos θ)`. Greater than 1 downwind, less than 1 upwind. |
| **Slope factor** | `exp(c_s · tan s)`. Greater than 1 uphill, less than 1 downhill. |
| **Moisture fraction** | Scalar that scales ignition probability. 1.0 means no suppression. |
| **Step** | One discrete time update of the simulation. About `time_step_s` seconds (12), a rough scale from one grass model (ADR-0023); not a calibrated duration. |
| **Reference engine** | The CPU implementation, treated as ground truth for the CUDA engine. |
| **Equivalence tolerance** | The maximum allowed difference per cell between CPU and CUDA probabilities (0.01). |
| **Run** | One submitted simulation request, from `queued` to a terminal state. |
| **Manifest** | JSON record of everything needed to reproduce a run. |
| **Contract** | A versioned interface document: `engine-interface.md` (engine) or `api.md` (HTTP). |
| **Provisional** | A parameter or model choice that is implemented but not calibrated or validated. |
| **Validation** | Comparison of model output with an observed fire. Not done in MVP. |
| **Checkpoint** | A dated progress note in `checkpoints/`, read by the next session. |
| **Sprint** | A fixed block of work with one goal and an exit criterion (`docs/plan.md`). |
| **Feature freeze** | 1 December 2026. No new features after this date. |
