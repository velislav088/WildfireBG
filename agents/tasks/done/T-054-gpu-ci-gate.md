# T-054: Run the GPU CI job only when engine inputs change

- **Status:** Done (PR #113 merged; main CI run 42810954162 passed with GPU skipped)
- **Owner:** agent:claude (lane takeover; CI is Codex's lane, and Codex reviews it)
- **Sprint:** 1
- **Depends on:** none
- **Linear issue:** WIL-91
- **Related ADRs:** none
- **Branch:** `ci/T-054-gpu-job-engine-inputs`

## Goal

Merging work that cannot affect the CUDA engine does not need the maintainer's laptop. Every
push to `main` started the `gpu` job on the self-hosted runner `wildfirebg-rtx5050`. On
10 November 2026 the laptop was unplugged and the runner offline, so every merge would have left
`main` with a queued job, and no issue could reach Done.

## Scope

**In scope**

- `.github/workflows/ci.yml`: `repo-checks` reports whether the push changed an engine input;
  the `gpu` job runs only then.
- `docs/runbook.md`: "GPU tests in CI".

**Out of scope**

- The homelab runner. The tests themselves. The runner guard.

## Acceptance criteria

- [x] A push to `main` that changes only documentation, `api/`, `web/` or `agents/` does not start the `gpu` job, and the workflow run finishes green with the runner offline. (Main run 42810954162 passed and printed `false`; the GPU job was skipped.)
- [x] A push to `main` that changes an engine input starts the `gpu` job exactly as before. (Real Git fixtures verify every watched input path sets the gate to `true`; the job's other conditions are unchanged. Hardware execution remains for the next engine merge.)
- [x] If the changed files cannot be determined (no previous commit, shallow history), the job runs. The gate fails safe.
- [x] The decision is printed in the `repo-checks` log on pull requests as well, so the rule can be checked before merging.
- [x] `docs/runbook.md` states the rule and what an agent does when its PR changes an engine input while the runner is offline: hold the merge and ask the maintainer to bring the laptop online.
- [x] CI is green on the PR.

## How to test

In any pull request, open the `repo-checks` job, step "Detect engine input changes": it prints
`Engine inputs changed since <sha>: true` or `false`.

## Notes for the agent

- Engine inputs: `sim/`, `config/`, `scripts/data/`, `scripts/ci/gpu_runner_guard*`, and
  `manifest.json` files under `data/`.
- A change to the `gpu` job itself does not trigger the job. It is checked by the next push that
  changes an engine input; say so in that pull request.
- Codex reviewed the step, corrected engine files renamed out of watched paths, and added
  four regression tests before merging. Both runner-guard tests also passed locally.

## Done when

PR #113 is merged and the next documentation-only merge shows a green `main` with the `gpu` job
skipped.
