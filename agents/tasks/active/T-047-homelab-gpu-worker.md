# T-047: Homelab GTX 1660 worker as the backup GPU

- **Status:** Code and docs prepared. Live acceptance awaits the deployed stack with PostgreSQL published on the tailnet.
- **Owner:** agent:codex
- **Sprint:** 2
- **Depends on:** M-19, T-024, M-20
- **Linear issue:** WIL-85
- **Related ADRs:** ADR-0018 (sections 1, 4, 9), ADR-0019, ADR-0010
- **Branch:** `feat/T-047-homelab-gpu-worker`

**Host change, 12 November 2026 (ADR-0022).** The public site runs on the homelab behind a
Cloudflare Tunnel, not on a VM. Where this brief says "the VM", read "the homelab".
So this worker runs on the same machine as the site. It is a native systemd service beside the
Compose project, because the containers have no GPU access there. It connects to PostgreSQL on
the homelab's tailnet address, as `wildfire_worker`, like any other remote worker. With it the
public site has a GPU whenever it is up. Do not use `sudo` on the homelab: if the service needs
a system unit or lingering to be enabled, write the exact commands for the maintainer in the
runbook and on the Linear issue.

## Goal

The homelab machine with the GTX 1660 (`sm_75`, Linux) computes runs for the public site whenever
it is powered on, without anyone logging in. The public site then has a GPU that does not
depend on the presentation laptop.

## Scope

**In scope**

- `deploy/worker/`: a systemd unit template and an install script for a Linux worker.
- `docs/runbook.md`: the homelab worker section.
- Reuse from T-024: the `wildfire_worker` role, the worker environment file, the landscape check.

**Out of scope**

- The GTX 1660 CUDA check itself (T-042, M-19). A CI runner on the homelab.
- Any `api/` change.

## Acceptance criteria

- [ ] One documented command installs the worker on the homelab: a Python environment with the API package, the CUDA engine built for `sm_75`, both landscapes verified against their manifests, and a systemd service that starts at boot and restarts on failure.
- [ ] The service runs as an unprivileged user. The database password lives in a root-readable environment file outside the checkout, never in git.
- [ ] With the homelab on and the laptop off, a run submitted on the public site succeeds and `GET /v1/runs/{id}` reports `cuda:` followed by the GTX 1660 device name. The run id and the device string are recorded in the checkpoint.
- [ ] With the homelab powered off in the middle of a run, the run is requeued and finishes on another worker, or fails with `engine_error` after the attempt limit. It never stays `running`. The observed behaviour is recorded.
- [ ] After a reboot of the homelab, the worker is claiming runs again without a login.
- [ ] The runbook says how to start, stop, check and update the homelab worker, and how to rotate its password.

## How to test

1. `systemctl status wildfirebg-worker` on the homelab shows the service active.
2. Stop the laptop worker. Submit a run on the public site. `device` starts with `cuda:` and
   names the GTX 1660.
3. `sudo reboot` on the homelab, wait, submit again.
4. Start a long run, cut the power or stop the network on the homelab, and watch the run.

## Notes for the agent

- **Access.** From the laptop: `ssh velislav@homelab`, with the laptop's existing key (12 November
  2026). The plain `ssh homelab` uses the Windows user name and is refused. If access is missing,
  comment on the Linear issue with the exact command that failed and take the next task.
- **The CUDA toolkit is in the home directory.** It was missing on 12 November and was installed
  without sudo: toolkit 12.9.1 in `~/cuda-12.9`, numpy in `~/wf-venv`. The M-19 check passed with
  it. It is not on the default `PATH`, so the worker's systemd unit must set
  `PATH=/home/velislav/cuda-12.9/bin:...` and `LD_LIBRARY_PATH=/home/velislav/cuda-12.9/lib64`, or
  the maintainer installs the toolkit system-wide first. Both landscapes are needed there; the
  Kresna rasters were copied to `~/WildfireBG/data/landscapes/kresna` and match the manifest.
- **CUDA build.** `scripts/dev/gpu_check_sm75.sh` (T-042) already builds with
  `-DWILDFIRE_ENABLE_CUDA=ON -DCMAKE_CUDA_ARCHITECTURES=75`. Build the worker's engine the same
  way. Do not install the worker until M-19 has a passing result.
- **Landscapes.** Build with `scripts/data/`, verify against the manifests, and copy the rasters
  from the laptop over the tailnet if they differ (ADR-0018, section 8).
- **Environment.** `WILDFIRE_WORKER_NAME=homelab-gtx1660`, `WILDFIRE_ENGINE_DEVICE=auto`, claim
  delay 0, connection as `wildfire_worker` to the VM's tailnet name. The table is in
  `docs/deploy-handoff.md`.
- **Two GPU workers at once.** Both have delay 0; whichever polls first takes the run. That is
  fine and needs no rule.
- If the repository is private when you do this (M-17), the homelab needs a read-only deploy key
  to clone. Ask the maintainer; do not create one yourself.

## Done when

Definition of done holds, the criteria above are met, and the benchmark row for the GTX 1660
(Claude Code, T-042) can be recorded from a real run.
