# T-024: Connect the laptop GPU worker to the deployed stack

- **Status:** Blocked (by T-045, T-046, T-014 and M-20). The laptop is on mains power since 12 November
- **Owner:** agent:codex
- **Sprint:** 1
- **Depends on:** T-045, T-046, T-014, M-20
- **Linear issue:** WIL-49
- **Related ADRs:** ADR-0018 (sections 4, 5, 9), ADR-0019, ADR-0015
- **Branch:** `feat/T-024-laptop-gpu-worker`

**Host change, 12 November 2026 (ADR-0022).** The public site runs on the homelab behind a
Cloudflare Tunnel, not on a VM. Where this brief says "the VM", read "the homelab".
The laptop connects to PostgreSQL on the homelab's tailnet name (`homelab`), not to
`wildfirebg-vm`. The CPU worker it falls back to is the one in the Compose project on the
homelab (`host-cpu`). This task now carries the project's claim to be distributed: it is the
worker on a second machine.

## Goal

Runs from the public site are computed on the RTX 5050 when the laptop worker is online, and on
the homelab otherwise. This is the first remote worker; the homelab GPU worker (T-047) reuses
the method.

## Scope

**In scope**

- `scripts/dev/remote_worker.ps1`: start, stop and status for the laptop worker.
- `deploy/sql/worker_role.sql`: the `wildfire_worker` role.
- `docs/runbook.md`: the remote worker section. Replace "Start the worker on the maintainer's
  laptop" in "Sections to complete".

**Out of scope**

- The homelab (T-047).
- Any `api/` behaviour change. If one is needed, stop and open an issue.
- A credential in git or in a log line.

## Acceptance criteria

- [ ] `deploy/sql/worker_role.sql` creates the role `wildfire_worker` with only what the worker needs: `SELECT, UPDATE` on `runs`, `INSERT, DELETE` on `run_outputs`, and nothing on `run_idempotency_keys`. The password is passed as a psql variable, never written in the file. A test or a recorded psql session shows the worker loop works with this role and that it cannot insert a run.
- [ ] `scripts/dev/remote_worker.ps1 start` starts one worker on the laptop against the VM's PostgreSQL over the tailnet, with `WILDFIRE_ENGINE_DEVICE=auto`, `WILDFIRE_WORKER_NAME=laptop-rtx5050`, claim delay 0 and the CUDA engine build. It reads the connection string from a local file ignored by git (`.env.worker`). `stop` and `status` work. It refuses to start when a landscape fails its checksum.
- [ ] With the laptop worker online, a run from the public site reports `cuda:NVIDIA GeForce RTX 5050 Laptop GPU`. With it stopped, the same request succeeds on the CPU worker and reports `cpu`. Both run ids are in the checkpoint.
- [ ] A run in progress when the laptop loses the network (Wi-Fi off) is requeued within about a minute and finishes on the CPU worker. A run abandoned three times fails with `engine_error`. Neither stays `running`. The observed times are in the checkpoint.
- [ ] The GPU worker and the self-hosted CI runner on the same laptop do not break each other: one GPU CI job was run while the worker was idle, and the result is recorded.
- [ ] The runbook covers: joining the tailnet, the `.env.worker` file, Windows sleep and power settings for a demo, start, stop, status, logs, and rotating the role's password.
- [ ] No database credential is in git or in a log line.

## How to test

1. On the VM: `psql -v worker_password=... -f deploy/sql/worker_role.sql` as the owner role.
2. On the laptop: `tailscale ping homelab`, then `scripts/dev/remote_worker.ps1 start`.
3. Submit a run on the public site, then `GET /v1/runs/{id}`: `device` starts with `cuda:`.
4. `remote_worker.ps1 stop`, submit again: `device` is `cpu`.
5. Start a 1000-step run on Kresna, turn Wi-Fi off after it is `running`, and time how long until
   it is `running` on the CPU worker.

## Notes for the agent

- **The laptop.** On 12 November 2026 it is on mains power, `nvidia-smi` shows the RTX 5050
  (driver 621.14), and the CUDA build passes the `gpu` tests
  (`checkpoints/2026-11-12-claude-planning.md`). The CI runner is a separate process that does not
  start by itself after a reboot or a logoff. Check
  first: `gh api repos/velislav088/WildfireBG/actions/runners` (the CI runner `wildfirebg-rtx5050`
  is on the same machine) and `nvidia-smi`. If the GPU is not there, comment on the Linear issue
  and take the next task.
- **Engine build.** The CUDA build is described in `docs/runbook.md` ("Choose the engine device")
  and `sim/README.md`. `auto` falls back to the CPU and logs `engine_cpu_fallback` (ADR-0015).
- **Landscapes on the laptop.** Both landscapes must verify against their manifests. The laptop
  is where the committed checksums were produced, so they should.
- **Grants.** The worker claims, renews and finishes (`UPDATE runs`), reads (`SELECT runs`),
  stores outputs (`INSERT run_outputs`) and sweeps retention (`UPDATE runs`,
  `DELETE run_outputs`). It never inserts a run and never touches idempotency keys. It does not
  run migrations: the VM's `migrate` service does.
- **`.env.worker`** is covered by `.env.*` in `.gitignore`. The script must not echo its
  contents.
- **Windows.** A sleeping laptop stops renewing its lease, which is the designed behaviour. The
  runbook still needs the power settings for a demo (no sleep on mains power, lid action).

## Done when

Definition of done holds, the criteria above are met, and the checkpoint names the next task
(T-047).
