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

For hosting, copy `.env.example` to `.env` **inside `deploy/`**, set a random URL-safe database
password and use `bash deploy/compose.sh up -d --build`. The wrapper validates private address
bindings and tunnel settings before enabling optional services. Do not enable profiles or
the tailnet override manually. No configuration file is sourced as shell code.

`WILDFIRE_PUBLIC_ORIGIN` is both the API CORS origin and the web's **build-time absolute API
origin**. Set it to the URL you will open. Rebuild `caddy` whenever that URL or port changes;
using an empty Vite API URL would select the app's mock backend. For a tailnet-only launch,
set the HTTP bind to the host's Tailscale IPv4, choose an unused port, and use that HTTP URL
as the origin. Keep the domain and tunnel token empty.

The wrapper publishes PostgreSQL on the Tailscale IPv4 only when `WILDFIRE_TAILNET_IP` is set.
It starts `cloudflared` only when the domain **and** token are set and the origin is the matching
HTTPS URL. The tunnel's dashboard route must point to `http://caddy:80`; Cloudflare handles TLS.
No certificate is requested by Caddy. A fixed dedicated subnet isolates proxy trust: Caddy trusts
the tunnel address's `CF-Connecting-IP` only, and overwrites the API's `X-Forwarded-For` with the
parsed client IP. The API trusts only Caddy's fixed address. Run uvicorn with proxy headers off.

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

T-014 is not complete until T-046 is merged, a rebased Compose run passes, and the outstanding
public/browser/reboot/operator checks are recorded. See the task brief and latest checkpoint.
