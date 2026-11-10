# Deployment: design summary and task order

Status, 10 November 2026: **decided, not built.** The maintainer's deployment decision (M-04) was
taken in the planning session of 10 November and is recorded in
[ADR-0018](decisions/ADR-0018-deployment-topology.md) (topology) and
[ADR-0019](decisions/ADR-0019-run-outputs-in-postgresql.md) (run outputs and queue rules). This
page is the map for whoever builds it. The ADRs are the authority; each task's brief in
`agents/tasks/active/` has the acceptance criteria.

The earlier version of this page (9 November) listed open questions and four gaps in `api/`. All
of them are now decided; the table at the end says where.

## Topology

```
                    Internet (HTTPS, port 443)
                              │
                 ┌────────────▼─────────────┐
                 │ VM, EU region            │      Tailscale tailnet (private)
                 │  caddy ── web build      │   ┌───────────────────────────────┐
                 │    └──▶ api (/v1/*)      │   │ Laptop, RTX 5050, Windows     │
                 │  worker-cpu (delay 3 s)  │   │  worker, device auto          │
                 │  postgres 16 ◀───────────┼───┤   name laptop-rtx5050         │
                 │   runs, run_outputs      │   ├───────────────────────────────┤
                 └──────────────────────────┘   │ Homelab, GTX 1660, Linux      │
                                                │  worker (systemd), device auto│
                                                │   name homelab-gtx1660        │
                                                └───────────────────────────────┘
```

- The VM alone serves the whole site. GPU workers are optional and may come and go.
- A remote worker needs exactly one thing: a PostgreSQL connection over the tailnet, as the
  role `wildfire_worker`. Outputs travel through that connection (ADR-0019).
- PostgreSQL is never published on the VM's public interface.

## Order

```
M-20 (maintainer: VM, domain, tailnet) ───────────────┐
T-045 outputs in PostgreSQL ─▶ T-046 queue rules ─────┴─▶ T-014 deploy ─▶ T-023 smoke test, uptime
                                                              ├─▶ T-024 laptop GPU worker ─▶ T-047 homelab worker
                                                              └─▶ T-016 final docs pass (after the freeze)
M-19 (maintainer: homelab on, SSH, GTX 1660 check) ─────────────────────────────▶ T-047
```

| Task | Linear | Owner | Due | What it delivers |
|------|--------|-------|-----|------------------|
| T-045 | WIL-83 | Codex | 12 Nov | Outputs stored in PostgreSQL; retention through the `expired` state |
| T-046 | WIL-84 | Codex | 14 Nov | Lease heartbeat, attempt limit, worker name, claim delay, landscape-aware claims |
| M-20 | WIL-93 | Maintainer | 13 Nov | The VM, the domain, the tailnet, Docker on the VM |
| T-014 | WIL-39 | Codex | 17 Nov | `deploy/`: Compose, images, Caddy, update, backup, landscapes; the site live |
| T-023 | WIL-48 | Codex | 18 Nov | `scripts/smoke.py` and the 30-minute uptime workflow |
| T-024 | WIL-49 | Codex | 20 Nov | The laptop GPU worker on the deployed queue; the `wildfire_worker` role |
| T-047 | WIL-85 | Codex | 24 Nov | The homelab GTX 1660 worker as a systemd service |

T-045 and T-046 need no machine and start now. T-014's files are written and built in CI
whether or not M-20 is done; only its on-VM checks wait. For that reason M-20 is not a formal
blocker of T-014 in Linear.

## Configuration, by host

Values that identify the maintainer's infrastructure (the domain, addresses, passwords) live only
in environment files on each host. `deploy/.env.example` documents every variable (T-014).

| Variable | VM `api` | VM `worker-cpu` | Laptop worker | Homelab worker |
|----------|----------|-----------------|---------------|----------------|
| `WILDFIRE_ENV` | `production` | `production` | `production` | `production` |
| `WILDFIRE_DATABASE_URL` | role `wildfire`, host `postgres` | role `wildfire`, host `postgres` | role `wildfire_worker`, host: the VM's tailnet name | same as the laptop |
| `WILDFIRE_ENGINE_DEVICE` | `cpu` | `cpu` | `auto` | `auto` |
| `WILDFIRE_WORKER_NAME` | – | `vm-cpu` | `laptop-rtx5050` | `homelab-gtx1660` |
| `WILDFIRE_WORKER_CLAIM_DELAY_S` | – | `3` | `0` | `0` |
| `WILDFIRE_LEASE_SECONDS`, `WILDFIRE_MAX_ATTEMPTS` | – | defaults (45, 3) | defaults | defaults |
| `WILDFIRE_OUTPUT_RETENTION_HOURS` | – | default (168) | default | default |
| `WILDFIRE_LANDSCAPES_DIR` | the mounted landscape directory | same | local directory with both landscapes | same |
| `WILDFIRE_CORS_ORIGINS`, `WILDFIRE_TRUSTED_PROXIES` | the public origin; Caddy's address | – | – | – |
| Limits (`WILDFIRE_MAX_*`, `WILDFIRE_RATE_LIMIT_PER_HOUR`) | the defaults | – | – | – |

The `api` container needs the engine binary (its health route calls `wildfire-sim --version`) and
the landscape directory (it validates the ignition cell). It does not need the runs directory
after T-045.

## Landscapes

Every host that runs the API or a worker needs `synthetic-01` and `kresna`. Rasters are built by
`scripts/data/` and never committed; each landscape's committed `manifest.json` pins their
SHA-256. A rebuild on another platform may not be byte-identical (`scripts/data/README.md`). So:

1. Build on the host, then verify against the manifest (`deploy/build-landscapes.sh`, T-014).
2. On a mismatch, copy the rasters from a host where they verify. Never edit a manifest to fit.
3. A worker checks the checksums itself and does not claim runs for a landscape that fails
   (T-046), so a bad copy degrades one worker instead of failing users' runs.

## Releases and deploys

Tag on `main` (`v*`, the existing release workflow), then on the VM: `deploy/update.sh <tag>`.
Rollback is the same command with the previous tag. No registry, no deploy job, no deploy secret
in GitHub (ADR-0018, section 7).

## Judging day

ADR-0018, section 9. In short: the VM and its CPU worker always answer; the homelab GTX 1660
worker gives the public site a GPU that does not depend on the presentation laptop; the laptop
runs the local stack (`docs/demo.md`) as the offline fallback; the video (M-11) covers the rest.

## Where the earlier open points were decided

| Point (9 November) | Decision |
|--------------------|----------|
| VM provider, region, size | ADR-0018 section 2; the maintainer creates it in M-20 |
| Domain | ADR-0018 section 3; configuration only, registered in M-20 |
| How the laptop worker reaches the VM | Tailscale tailnet, PostgreSQL only (ADR-0018 section 4) |
| CPU worker on the VM | Yes (ADR-0018 section 5) |
| Rate limits and caps | Defaults kept (ADR-0018 section 6) |
| Gap 1: outputs stay where the worker runs | Outputs in PostgreSQL (ADR-0019 section 1, T-045) |
| Gap 2: no GPU-first preference | Claim delay on the CPU worker (ADR-0019 section 4, T-046) |
| Gap 3: no retry limit, long lease | Heartbeat lease and attempt limit (ADR-0019 section 3, T-046) |
| Gap 4: landscapes on every worker | Verify by checksum, claim only what you can serve (ADR-0019 section 5, T-046) |
