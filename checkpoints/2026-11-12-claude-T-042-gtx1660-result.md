# Checkpoint: 2026-11-12, claude, T-042 GTX 1660 result

- **Agent:** claude
- **Session length:** part of the planning session of 12 November
- **Sprint:** 1
- **Branch(es):** `docs/T-042-gtx1660-result`
- **PR(s):** the pull request that carries this file. Not merged.

## Done this session

- Ran `scripts/dev/gpu_check_sm75.sh` on the homelab (GTX 1660, `sm_75`, Ubuntu 24.04) at commit
  `9876ff7`, over SSH from the laptop as the maintainer's user.
- The CUDA toolkit was missing there. `--check-only` printed `MISSING: nvcc not found` and
  `MISSING: numpy`. Installed without sudo: CUDA toolkit 12.9.1 in `~/cuda-12.9` (NVIDIA runfile,
  toolkit only) and numpy in `~/wf-venv`. The script then found every prerequisite.
- First full run: 17 of 17 `gpu` tests passed with the Kresna scenario skipped (no tile on the
  homelab). Copied `fuel.tif` and `elevation.tif` from the laptop, checked their SHA-256 against
  the manifest on the homelab, and ran the script again: 17 of 17 passed, none skipped.
- Recorded the second run in `docs/model/benchmarks.md` (new section "Second GPU: GTX 1660"), and
  brought the statements that said the card was untested up to date: report section 4 and
  section 9, appendix C and E, the Bulgarian report (section 4 and section 9) with its
  `numbers.md`, `docs/presentation/qa.md` question 21 and the real-versus-simplified sheet.

## Decisions made or changed

- None. No engine change: the `sm_75` run found no defect.

## Contracts touched

- `docs/engine-interface.md`: none
- `docs/api.md`: none
- `config/spread_model.yaml`: none

## Tests and checks

Hardware: NVIDIA GeForce GTX 1660, driver 595.99.02, 6144 MiB; CUDA 12.9 (V12.9.86); Intel Core
i5-9400F; GCC 13.3.0; Linux 6.8.0-149-generic. Result file written 2026-11-12T11:52:27Z.

- `ctest -L gpu`: 17 of 17 passed, 0 skipped, 106.69 s.
- Equivalence, seeds 11, 22, 33, five scenarios: maximum difference 0 in each; burned-cell counts
  65,503, 48,770, 14,752, 48,221 and 59,165, the same as on the RTX 5050.
- Speed, 512 × 512, 500 members, 400 steps, median of 5: CPU 7.73 s, 5.74 s, 8.57 s, 3.44 s; CUDA
  0.394 s, 0.296 s, 0.431 s, 0.200 s; 19.6×, 19.4×, 19.9×, 17.2×.
- `node scripts/docs/build_pdf.mjs report`: 5 pages, 4 open `[TODO]` markers, the same as on `main`.
  `brochure`: 2 pages.
- `bash scripts/check_commits.sh origin/main HEAD`, `bash scripts/check_spdx.sh`, `git diff --check`:
  clean.

## Blockers and open questions

- None for this task.
- The Bulgarian report is at its limit of 5 pages on `main` already. The paragraph on workers on
  several machines (after T-045 and T-046) must replace its `[TODO]` text, not add to it.

## Proposals outside scope

- Report section 8 still says that the GPU job "is skipped when that machine is offline". Since
  T-054 it runs after a merge to `main` that changes an engine input, and it queues if the runner
  is offline. For the fact pass (T-015).
- Report section 9 still words "validation against the Kresna 2017 fire" as it was before the
  comparison ran. For T-015.

## Next three actions

1. [claude] [WIL-84 T-046] Queue rules for remote workers, once T-045 (#127) is reviewed.
2. [codex] [WIL-85 T-047] The homelab worker can rely on this result. The toolkit is in
   `~/cuda-12.9`, not on the default `PATH`.
3. [claude] [WIL-50 T-015] The two proposals above, at the fact pass.

## Notes for the next session

On the homelab, before a CUDA build: `export PATH=$HOME/cuda-12.9/bin:$PATH`,
`export LD_LIBRARY_PATH=$HOME/cuda-12.9/lib64` and `source ~/wf-venv/bin/activate`. The clone is
`~/WildfireBG`, its build `sim/build-sm75`, the result `gpu-check-sm75-result.md` and the logs
`sim/build-sm75/check-logs/`.
