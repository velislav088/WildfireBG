# Docker deployment

From a fresh clone with Docker Engine/Desktop and Compose v2.24+:

```sh
docker compose -f deploy/docker-compose.yml up -d --build
```

Open <http://127.0.0.1:8180>. This builds the real CPU engine and web client, generates and
verifies `synthetic-01`, migrates PostgreSQL 16, then starts the API, CPU worker and Caddy.
First startup needs internet access to download dependencies; map base tiles also need internet.
The default database password is for this loopback-only demo. PostgreSQL has no published port.
Stop with `docker compose -f deploy/docker-compose.yml down`; named volumes retain data.
Deleting volumes destroys that project's database and generated landscapes.

For public hosting on Linux, use Tailscale Funnel and Docker Engine 28 or later. Copy
`.env.example` to `.env` **inside `deploy/`**, set a random URL-safe database password and set
`WILDFIRE_PUBLIC_ORIGIN` to the HTTPS Funnel URL. Keep `WILDFIRE_HTTP_BIND=127.0.0.1` and
leave the Cloudflare token empty. Run `bash deploy/compose.sh up -d --build`, then publish
the dedicated loopback port with `tailscale funnel --bg <port>` using `WILDFIRE_FUNNEL_PORT`.
Enable both Docker and `tailscaled` at boot as shown in the operations guide. The wrapper
validates settings and selects the Compose files and profiles for the mode.

The web image always uses `VITE_API_BASE_URL=/`, so the browser reaches `/v1/*` on the origin
that served the page. `WILDFIRE_PUBLIC_ORIGIN` configures API CORS. Changing it needs an API
container recreation through `bash deploy/compose.sh up -d`, with the same web image.
For private HTTP access on the tailnet, use an HTTP origin with the host's Tailscale IPv4 and
set `WILDFIRE_HTTP_BIND` to that address.

Cloudflare is an optional alternative. Set `CLOUDFLARE_TUNNEL_TOKEN` and use the Cloudflare
HTTPS URL as the public origin. The dashboard service URL remains `http://caddy:80`.
Caddy accepts `CF-Connecting-IP` only from the fixed `cloudflared` address on port 80, and
accepts the `X-Forwarded-For` written by `tailscaled` only via the host's gateway on the
dedicated Funnel listener. Caddy sends one client IP to the API. The API trusts only Caddy's
fixed `/32` with uvicorn proxy handling disabled. See the operations guide for host isolation.

Leave `WILDFIRE_TAILNET_IP` empty for unattended startup. If a remote worker needs PostgreSQL,
set it to the host's Tailscale IPv4 once the OS has assigned that address. The optional bind
can prevent PostgreSQL from restarting if Docker starts first after a power cut.
See [Remote laptop worker](../docs/runbook.md#remote-laptop-worker) for the PostgreSQL
role, Windows launcher and GPU CI coordination. See
[Homelab GTX 1660 worker](../docs/runbook.md#homelab-gtx-1660-worker) for the native
CUDA worker and its systemd user service.

The runtime API user is unprivileged; landscapes are mounted read-only for API/worker. The
initialization container owns only this project's volumes. `runs` is worker scratch storage
(and allows pre-T-045 integration testing); after T-045 the API reads outputs from PostgreSQL.
Worker health checks establish process/database liveness; they do not prove a simulation finished.
Docker restart policies restart exited services after host boot; an unhealthy status alone does
not restart a running process. Inspect logs and restart the affected service when needed.

Operations are documented in [the runbook](../docs/runbook.md#docker-hosting): verified landscape
build/copy, first deploy, tag update/rollback, backup/restore, logs, disk use and secret rotation.
Backup scripts require Bash and GNU coreutils (Linux host). No Docker socket or host root mount
is passed to an application container. The hosting wrapper stamps the current Git commit into
the engine's generated version header; updates stamp the newly checked-out tag. CI also passes
its commit explicitly. The Docker-only local demo reports `unknown` unless you supply the
`WILDFIRE_ENGINE_COMMIT` build argument; `.git` is never sent to the builder.

See the task brief and latest checkpoint for the public browser, rate-limit, reboot and
operator acceptance checks.
