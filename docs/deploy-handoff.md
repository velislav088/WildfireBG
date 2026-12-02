# Deployment: design summary and task order

The authority is ADR-0018/0019, amended by [ADR-0022](decisions/ADR-0022-homelab-host-and-tunnel.md)
and the maintainer's 12 November domain correction. The host is the **homelab**, with no VM
for now. The name and domain remain open. No account or domain is created by an agent.

## Topology

```text
Public browser -> Cloudflare HTTPS -> cloudflared -> Caddy HTTP -> API -> PostgreSQL 16
Tailnet browser --------------------> Caddy          CPU worker -> PostgreSQL
Laptop RTX 5050 worker ------------------ private tailnet -----> PostgreSQL
Homelab GTX 1660 native worker ---------------------------------> PostgreSQL
```

The project `wildfirebg` owns only its network, containers and volumes. On the homelab,
Caddy binds a configurable tailnet address/port; it never binds a LAN/public interface.
PostgreSQL has no published port unless a tailnet IPv4 is configured. The optional tunnel
routes to `http://caddy:80`; Caddy requests no certificate. Caddy trusts the tunnel's fixed
address and sends the resolved client address to an API that trusts only Caddy.

## Two-stage launch

1. Docker-only localhost quick start, then the homelab tailnet launch, without a domain/token.
   This is enough for testing the laptop and homelab GPU workers.
2. After the maintainer decides the name/domain and prepares the tunnel, set domain, token
   and matching HTTPS origin in `deploy/.env`, then rebuild/restart through `compose.sh`.
   No Compose or source file changes are needed. The web's absolute API origin is baked into
   its build, so changing it requires a web rebuild.

See [deployment operations](deployment-operations.md) and [the runbook](runbook.md#docker-hosting).

## Order and ownership

| Task | Owner | Requirement |
|------|-------|-------------|
| T-045 | Claude Code; Codex reviews | Atomic PostgreSQL outputs and retention |
| T-046 | Claude Code; Codex reviews | Heartbeat, attempts, GPU preference, verified landscape claims |
| T-014 | Codex; Claude Code reviews | Write/build now; merge after T-046 and a rebased Compose run |
| M-20, M-22 | Maintainer | Tunnel/account, then name/domain; needed only for public access |
| T-023 | Codex | Smoke script can start locally while public configuration waits |
| T-024 | Codex | Laptop worker, limited database role; uses tailnet deployment |
| T-047 | Codex | Native homelab GPU worker as systemd service |
| T-056, T-055 | Codex | Laptop runner at logon; dependency triage after queue work |

## Configuration

`deploy/.env.example` documents operator inputs. API and CPU worker use `production` and
the owner database role; the worker uses device `cpu`, name `host-cpu`, claim delay `3`,
lease `45` and maximum attempts `3`. The API preserves caps 512/2000/30/65536. Outputs
have a 16 MiB per-file maximum and 168-hour retention. GPU workers use device `auto`,
delay `0`, distinct names and the limited remote-worker role from T-024. Each worker also has a
public label in `WILDFIRE_WORKER_PUBLIC_NAME` (`Homelab CPU`, `Homelab GTX 1660`, `Laptop RTX 5050`);
only that label appears on `/v1/workers` and the cluster page, never the internal name.

Every host verifies both landscape rasters against committed manifests. A mismatch stops
initialization; copy known-good rasters instead of changing pins. API/CPU mount the same
landscape volume read-only. API needs the CPU engine binary for health/version and rasterio
for ignition validation. After T-045 it serves results from PostgreSQL, not worker disk.

## Releases and judging

Manual tagged deploys only: `bash deploy/update.sh <v-tag>`, including rollback to a prior
tag on main. No registry or deploy secret in GitHub. Backups omit output data; the runbook
explains expired restored results. The host and CPU fallback serve the app while GPUs come
and go. Judging fallbacks are the native laptop stack and the backup video. Review host
uptime on 24 November; a later VM uses these same host-neutral deployment files.
