# Checkpoint: 2026-11-09, claude, T-022 report fact review

- **Agent:** claude
- **Session length:** one session
- **Sprint:** 2
- **Branch(es):** `docs/T-022-report-review` (worktree `C:/Users/Gigabyte/Projects/WildfireBG-t022`)
- **PR(s):** the T-022 review PR (Linear WIL-40). WIL-40 stays In Progress: length waits on M-08.

## Done this session

- Read CLAUDE.md, the takeover, T-022 and M-07 checkpoints, the brief, and Linear WIL-40, 41, 42,
  36, 50 and 52. No unmerged T-022 work existed: #36 and #38 are merged. Started from `origin/main`
  at 1c9ccc7.
- Checked `docs/report/report.md` section by section against `model.hpp`, `engine_cpu.cpp`,
  `engine_cuda.cu`, `precompute.hpp`, `cli.cpp`, `config.cpp`, `config/spread_model.yaml`, the model
  spec, `benchmarks.md`, the engine and API contracts, `docs/architecture.md`, the runbook,
  `docs/demo/README.md`, `sources.md`, `ATTRIBUTION.md` and the Kresna manifest.
- Corrections:
  - Section 4 said the user picks `--device`. Since ADR-0015 the operator sets
    `WILDFIRE_ENGINE_DEVICE` (cpu, cuda strict, auto with CPU fallback), and the run reports `device`.
  - The attribution quote was labelled "exact" but dropped the footer's Open-Meteo line. It is now quoted in full.
  - Section 7 described a manual multi-step start. It now uses `demo.ps1` / `demo.sh` from the runbook,
    and says plainly that there is no public deployment (T-014).
  - Determinism is now scoped as the contract scopes it (CPU, same compiler and platform). The API
    picks the seed per run.
- Additions (all from verified sources):
  - Step order and its consequence: a cell spreads in `burn_steps` − 1 steps
    (`StepRule.CountdownRunsBeforeSpread`).
  - **`time_step_s` is parsed but used by no formula.** The report now says steps are not clock time.
  - Fuel table, a worked probability example, and the ensemble and burn-probability definition with
    a numeric example.
  - Why the GPU is faster, and how the two engines are kept identical.
  - Scope of the equivalence result (one GPU, 15 runs, GPU CI gated), and why equivalence is not accuracy.
  - Three timing levels kept apart: CLI benchmark, `runtime_ms`, browser wall time. In-app Kresna rows
    (CUDA 1.26 s / 4.4 s, CPU 6.95 s / 8.5 s): about 5.5× on that scenario, against 9.8–13.4× in the
    benchmark, with the report saying they are not comparable.
  - Observed-versus-assumed inputs table, what the real terrain adds, and a checked/not-checked table
    in section 6.
  - The Figure 2 caption now gives the 1.4° placement limit.
  - The header lists exactly what is needed from the maintainer.
- Figures: both checked. Labels, components and caption numbers match the repository and demo
  record. Not redrawn. The device policy is described in the Figure 1 caption instead.
- Brief: the status and remaining work were updated, because the figures are done.

## Decisions made or changed

- None. The body is now longer than 5 pages on purpose. It will be cut once M-08 fixes the length.

## Contracts touched

- None.

## Tests and checks

- Link check (scratchpad script, as in the T-022 draft checkpoint): 85 relative links, 0 missing files or
  GitHub heading anchors.
- All 9 table rows copied from `docs/model/benchmarks.md` appear verbatim. The in-app rows and
  numbers appear in `docs/demo/README.md`.
- Computed values (fuel table's last two columns, worked example) recomputed from the config.
- `scripts/check_commits.sh origin/main HEAD`: all subjects conform. Docs only; the engine suite was not re-run.

## Blockers and open questions

- M-08 (WIL-41): length, format and language. M-09 (WIL-42): perimeter go or cut, by 26 November.
  T-014 (WIL-39): public address.

## Proposals outside scope

- For T-015 (WIL-50), the final fact pass, in `docs/model/spread-model.md`:
  - The heading still says "v0.1"; the model is 0.2-provisional.
  - It does not say that `time_step_s` is unused by the engine.
  - It could state the `burn_steps` − 1 consequence of the step order.
- `sim/include/wildfire/model.hpp` header comment still says the CUDA engine "will" use it (stale since T-005).
- `docs/architecture.md`: the diagram says "CUDA (Sprint 1)", and "Open architecture questions" still
  asks whether the worker is a separate process, which is settled.
- Optional model decision for the maintainer: either use `time_step_s`, for example to label steps in
  the UI, or remove it in a future schema version. Removing it needs an ADR.

## Linear updates for the maintainer

- WIL-40: comment with the PR and a summary. State unchanged (In Progress).

## Next three actions

1. [maintainer] WIL-40: read `docs/report/report.md` once and mark what you cannot explain. The header
   lists the four inputs needed.
2. [maintainer] WIL-41 M-08: confirm length, format and language. Then [claude] WIL-40: cut to length.
3. [maintainer] WIL-42 M-09: go or cut by 26 November. Then [claude] WIL-36 T-011, or the cut text in section 6.

## Notes for the next session

- The model doc fixes listed above are small and could be folded into T-015 rather than waiting.
