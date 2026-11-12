# T-042: GTX 1660 (sm_75) CUDA check script and recorded result

- **Status:** In review (the script is merged in #76; the check passed on 12 November and its result is in the pull request `docs/T-042-gtx1660-result`)
- **Owner:** agent:claude
- **Sprint:** 1
- **Depends on:** M-19 (the check is run on the homelab) for the first three criteria
- **Linear issue:** WIL-75
- **Related ADRs:** ADR-0008, ADR-0013, ADR-0018 (section 9)
- **Branch:** `feat/T-042-gpu-check-sm75` (merged, #76); the result row goes on `docs/T-042-gtx1660-result`

Written from Linear WIL-75 on 12 November 2026, because the issue was taken on 9 November without a
brief. The acceptance criteria are the issue's, unchanged.

## Goal

The CUDA engine is only compile-checked for `sm_75`. Run it for real on the maintainer's GTX 1660
(Turing) in the homelab and record the result. The GTX 1660 is the backup GPU for the judging
window (ADR-0018, section 9), so the homelab worker (T-047) does not start before this passes.

## Scope

**In scope**

- `scripts/dev/gpu_check_sm75.sh` (merged): checks `nvidia-smi` and `nvcc`, builds with
  `-DWILDFIRE_ENABLE_CUDA=ON -DCMAKE_CUDA_ARCHITECTURES=75`, runs `ctest -L gpu`, runs
  `sim/bench/run_benchmarks.py`, and writes `gpu-check-sm75-result.md`. No sudo.
- The runbook section "GTX 1660 (sm_75) check on Linux" (merged).
- `docs/model/benchmarks.md`: a second hardware row (GTX 1660, `sm_75`) from the pasted result, and
  any difference from the `sm_120` results. Then the flagged GTX 1660 answer in
  `docs/presentation/qa.md` and the GTX 1660 sentence in the reports.

**Out of scope**

- Any engine change. If the `sm_75` run finds a defect, stop and report to the maintainer.
- The homelab worker (T-047) and a CI runner on the homelab.

## Acceptance criteria (WIL-75)

- [ ] The script runs end to end on the Linux homelab with only documented prerequisites and fails
      with clear messages otherwise.
- [ ] The equivalence result on `sm_75` is at most 0.01, or the exception is explained and the
      maintainer told.
- [ ] `docs/model/benchmarks.md` has the GTX 1660 row with driver, CUDA version and speed.
- [x] CI is green (#76).

## How to test

On the homelab, from a fresh clone (the repository is public):

```sh
git clone https://github.com/velislav088/WildfireBG.git && cd WildfireBG
bash scripts/dev/gpu_check_sm75.sh --check-only   # prerequisites only, a few seconds
bash scripts/dev/gpu_check_sm75.sh                # build, GPU tests, benchmark: about 10-20 min
cat gpu-check-sm75-result.md
```

Expected: no `MISSING:` line, every `gpu` test passes, and the summary says PASS against the 0.01
tolerance. The Kresna scenario is reported as skipped unless the tile was built there.

## Notes for the agent

- **State on 12 November 2026.** The check ran and passed. Login from the laptop is
  `ssh velislav@homelab` with the laptop's key. The CUDA toolkit was missing (`MISSING: nvcc not
  found`); toolkit 12.9.1 was installed without sudo in `~/cuda-12.9`, and numpy in `~/wf-venv`.
  To run the script again there: `export PATH=$HOME/cuda-12.9/bin:$PATH`,
  `source ~/wf-venv/bin/activate`, then the commands above in `~/WildfireBG`.
- The result file is `~/WildfireBG/gpu-check-sm75-result.md` on the homelab. The row in
  `docs/model/benchmarks.md` is copied from it in the pull request `docs/T-042-gtx1660-result`.
- The script was tested end to end on the RTX 5050 with `--arch 120` on 9 November.
- Record only what the pasted file says. No estimated or expected numbers in `benchmarks.md`.

## Done when

Definition of done holds and the three open criteria above are met.
