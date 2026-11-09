# Deployment handoff (T-014, T-023, T-024)

Status, 9 November 2026: **not started**. All three tasks wait on the maintainer's deployment decision
(M-04). This page lets whoever picks them up start at once. It changes nothing in `api/` or CI. Facts
come from the files linked; anything that is a recommendation says so.

## Order

```
M-04 decided ─▶ T-014 deploy on the VM ─▶ T-023 smoke test and uptime watch
                         └──────────────▶ T-024 laptop GPU worker joins the VM's queue
```

T-024 also depends on T-019 (device selection), which is done ([ADR-0015](decisions/ADR-0015-api-engine-device.md)).

## What M-04 must answer first

From the M-04 issue and [ADR-0011](decisions/ADR-0011-deployment-compose-caddy-vm.md) (status
**Proposed**):

| # | Question | Needed by | Current state |
|---|----------|-----------|---------------|
| 1 | VM provider, region, size, budget | T-014 | DigitalOcean credit of about 200 euro reported (Student Pack); to be confirmed with its expiry |
| 2 | Domain, or the provider's hostname | T-014, T-023 | Not chosen. Caddy needs a domain for automatic HTTPS |
| 3 | How the laptop worker reaches the VM | T-024 | Not chosen: private tunnel to PostgreSQL (WireGuard or Tailscale), or an HTTPS claim endpoint |
| 4 | A CPU worker on the VM as fallback | T-014, T-024 | Recommended in M-04: yes, with the GPU worker preferred when online |
| 5 | Rate limits and caps | T-014 | Defaults: 30 runs per hour per address, 2000 members, 512 grid ([`api/README.md`](../api/README.md)) |
| 6 | **New: how run outputs get to the VM** | T-024 | Not asked yet; see "Gaps" below |

After M-04: set ADR-0011 to Accepted with the answers (maintainer approval), then T-014 starts.

## Gaps found in the current code (for M-04 and for Codex)

These come from reading `api/wildfirebg_api/` on `main` (c01a990). None is fixed here.

1. **Outputs are written where the worker runs.** The worker writes `burn_probability.tif` and
   `run_manifest.json` to its own `WILDFIRE_RUNS_DIR` (`worker.py`), and the API server serves files
   from its own `WILDFIRE_RUNS_DIR` (`service.py`, `main.py`). A worker on the laptop would leave the
   files on the laptop, where the API on the VM cannot serve them. Options: a shared or synced
   directory over the tunnel, an upload step to the VM, or storing outputs in PostgreSQL. This is an
   `api/` change and may touch `docs/api.md`, so it needs the maintainer's approval (and an ADR if the
   contract changes).
2. **No GPU-first preference.** Workers claim the oldest queued run (`ORDER BY created_at, id ...
   FOR UPDATE SKIP LOCKED`, `queue.py`). With a CPU worker on the VM and the GPU worker on the laptop,
   whichever polls first takes the run. "GPU first" (M-04 question 4) needs either a delay on the CPU
   worker's claim or a priority rule.
3. **No retry limit.** An expired lease returns the run to `queued` (`queue.py`, lease at least 300 s).
   There is no attempt counter, so a run that always loses its worker would be requeued without end.
   T-024 requires "retried or fails with `engine_error`, never hangs forever"; an attempt limit would
   make that true.
4. **Same landscapes on every worker.** Each worker resolves `landscape_id` from its own landscape
   roots (`WILDFIRE_LANDSCAPES_DIR`, `WILDFIRE_EXTRA_LANDSCAPES_DIRS`). The Kresna rasters are built
   locally ([`scripts/data/README.md`](../scripts/data/README.md)), so the VM and the laptop must both
   build them. The engine checks the raster checksums against the tile's `manifest.json`.

## T-014: deploy with Docker Compose and Caddy (Codex)

Needs M-04 answers 1, 2, 4 and 5.

1. Accept ADR-0011 with the M-04 answers.
2. Add `deploy/docker-compose.yml` with: API, worker (CPU, `WILDFIRE_ENGINE_DEVICE=cpu`), PostgreSQL 16
   with a named volume, and Caddy serving the static web build and proxying `/v1/` to the API.
3. Images: the API and worker need the engine binary (built from `sim/` with CMake) and the landscape
   files. Build the Kresna tile in the image build or on the VM, never in git.
4. `deploy/Caddyfile` for the domain. Set `WILDFIRE_TRUSTED_PROXIES` to Caddy's address so rate
   limits see the real client ([`api/README.md`](../api/README.md)). Set `WILDFIRE_CORS_ORIGINS` to
   the public origin and `WILDFIRE_ENV=production`.
5. Add any new variable to `.env.example`. No secret in git.
6. `restart: unless-stopped` on every service, so a host reboot brings everything back.
7. Runbook ([`docs/runbook.md`](runbook.md)): deploy, update, rollback, database backup and restore.
8. CI builds the images (Docker is not available on Codex's laptop; verify on the VM).
9. The maintainer follows the runbook once from scratch; fix what fails.

## T-023: smoke test and uptime watch (Codex)

Needs T-014 deployed and the domain.

1. `scripts/smoke.sh <url>` (or Python): `GET /v1/health`, `GET /v1/landscapes`, submit one small run
   (a burnable point, for example on `synthetic-01`), poll until `succeeded`, then fetch
   `burn_probability.tif`. Exit non-zero on any failure. Burnable and non-burnable test points are
   listed in [`docs/demo/README.md`](demo/README.md#five-minute-walkthrough-cpu-synthetic-and-kresna).
2. A scheduled workflow every 30 minutes until 4 December, reading the URL from a repository
   variable, never from git; notify the maintainer on failure. Remove the schedule after the
   competition. (CI change: Codex.)
3. Note that each smoke run counts against the rate limit (30 per hour per address).
4. Add a "site is down" section to the runbook. Check once from a phone network.

## T-024: laptop GPU worker on the deployed queue (Codex)

Needs T-014, M-04 answer 3, and a decision on gaps 1 to 3.

1. Set up the connection chosen in M-04 (outbound only from the laptop, per
   [ADR-0010](decisions/ADR-0010-worker-hosting.md)).
2. Solve how outputs reach the VM (gap 1).
3. Start the worker with `WILDFIRE_ENGINE_DEVICE=auto` and the CUDA engine, so it falls back to the
   CPU with a logged `engine_cpu_fallback` if CUDA fails ([runbook](runbook.md#choose-the-engine-device)).
4. Test: laptop online gives `cuda:NVIDIA GeForce RTX 5050 Laptop GPU`; laptop off, the VM's CPU
   worker succeeds; laptop unplugged mid-run, the run is retried or fails, and never waits forever
   (gap 3).
5. Runbook: Windows sleep and power plan, how to start and stop the worker, no database credential in
   git.

## Fallbacks for judging day

- The local stack on the demo laptop ([`docs/demo.md`](demo.md)) works without the VM.
- The backup demo video (M-11) and the recorded screenshots in `docs/demo/`.
