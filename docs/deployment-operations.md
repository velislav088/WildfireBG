# Deployment operations (T-014)

This page supplements [the runbook](runbook.md#docker-hosting). Run commands from the repository
root on Linux with Docker Engine 28+, Compose v2.24+, Bash, GNU coreutils and Git. The
maintainer performs system administration steps. Leave unrelated containers alone.

## First deploy

1. Inventory `docker ps` and `docker network inspect $(docker network ls -q)` locally on the
   host. Keep the private output on the host; never commit its addresses. Select an unused
   Compose subnet and two unused loopback ports. If you change the subnet, set its dynamic
   pool, gateway, Caddy and tunnel addresses together in `deploy/.env`.
2. Clone into a dedicated directory. Copy `deploy/.env.example` to `deploy/.env`, restrict it
   with `chmod 600 deploy/.env`, and set a random URL-safe database password (24+ characters).
   Keep `WILDFIRE_HTTP_BIND=127.0.0.1` and the Cloudflare token empty. Set
   `WILDFIRE_PUBLIC_ORIGIN` to the HTTPS URL for this node's Tailscale DNS name, without
   a trailing slash. Get the name from the Tailscale admin console. Leave
   `WILDFIRE_TAILNET_IP` empty for unattended startup.
3. Run `bash deploy/compose.sh up -d --build`. Inspect
   `bash deploy/compose.sh ps` and `bash deploy/compose.sh logs --tail 100`.
4. Run `bash deploy/build-landscapes.sh` for both synthetic and Kresna. It downloads about
   45 MB of terrain source data; the first synthetic landscape is automatic. Each raster must
   match its committed manifest. On mismatch, **do not edit the manifest**: copy the rasters
   from a host where they verify into this project's landscape volume. For example create
   a temporary landscapes container using `docker compose -f deploy/docker-compose.yml create
   landscapes`, identify that container with `docker compose -f deploy/docker-compose.yml ps
   -aq landscapes`, then `docker cp` the verified landscape directory into its `/landscapes/`.
   Run `bash deploy/build-landscapes.sh --verify-only` before restarting consumers. Reuse the
   same project name/environment for direct Compose commands; use `--env-file deploy/.env`
   if your working directory differs. Containers need no source data cache to serve results.
5. Restart API/worker after adding Kresna with `bash deploy/compose.sh restart api worker-cpu`.
   Enable Funnel as described below. Open its URL, submit one run per landscape, verify the
   overlay and record IDs.
   `bash deploy/compose.sh exec -T api python deploy/check_stack.py` independently checks
   health, SPA fallback, real runs and both downloads for every installed landscape.
6. Compare the original unrelated container IDs/start times/ports with `docker ps` afterwards.
   Ask the maintainer to repeat these instructions from scratch. Record failures and fixes.

### Tailscale Funnel

Enroll the homelab as a persistent Tailscale node. Enable MagicDNS and HTTPS for the tailnet
and allow Funnel on this node through the tailnet policy. Keep the node authorized across
reboots and account for device key expiry in the Tailscale admin console. The Funnel URL
stays the same while the node and tailnet DNS names stay the same. The maintainer enables
both system services on the Linux host.

```sh
sudo systemctl enable --now docker.service tailscaled.service
systemctl is-enabled docker.service tailscaled.service
```

Set the shell variable below to the same unused port you configured as `WILDFIRE_FUNNEL_PORT`
in `deploy/.env` (8181 by default). `compose.sh` has already published that port to host
loopback for the dedicated Caddy listener. The ordinary HTTP listener still uses
`WILDFIRE_HTTP_PORT` (8180 by default). Apply the host restrictions below before enabling
Funnel.

```sh
WILDFIRE_FUNNEL_PORT=8181
tailscale funnel --bg "$WILDFIRE_FUNNEL_PORT"
tailscale funnel status
```

Compare the HTTPS URL printed by Funnel with `WILDFIRE_PUBLIC_ORIGIN`. From a network outside
the tailnet, check `curl --fail --show-error 'https://<funnel-host>/v1/health'` for JSON with
`"status":"ok"`, then check the site and the two-client rate limit. To turn this Funnel off,
run `tailscale funnel --https=443 off` for the default public HTTPS port.

Tailscale's HTTP proxy overwrites `X-Forwarded-For` with the connection source. Caddy accepts
that header via the Docker bridge gateway's `/32` on container port 81 and rejects other
peers on that port. Port 80 trusts `CF-Connecting-IP` only from the Cloudflare container.
Keep the Funnel publish on `127.0.0.1` and the bridge in Docker's default NAT mode. Reserve
this backend port for `tailscaled` and keep untrusted workloads off the host network and the
project bridge. The gateway identifies the host hop, so use the host firewall to limit who
can reach it locally.

With root-running `tailscaled` on Linux, the maintainer can add the following table to the
host's persistent nftables rules. Substitute the configured host Funnel port and Caddy
Compose address. The two rules cover the loopback publish and direct host traffic to the
Caddy container, including destination NAT. Verify that the rules load at boot and that an
unprivileged request to either backend address fails while public Funnel health succeeds.

```nft
table inet wildfirebg_funnel {
    chain local_output {
        type filter hook output priority filter; policy accept;
        ip daddr 127.0.0.1 tcp dport <funnel-port> meta skuid != 0 reject with tcp reset
        ip daddr <caddy-compose-ip> tcp dport 81 meta skuid != 0 reject with tcp reset
    }
}
```

### Limits and security headers

`docs/security.md` explains the limits, headers and container settings. Overrides go in
`deploy/.env` and take effect with `bash deploy/compose.sh up -d`:
`WILDFIRE_RATE_LIMIT_PER_HOUR` (runs per visitor per hour, default 30; use 120 while a jury
behind one network tries the site), `WILDFIRE_REQUEST_LIMIT_PER_MINUTE` (default 1,800) and
`WILDFIRE_MAX_QUEUED_RUNS` (default 100) and `WILDFIRE_QUEUED_DEADLINE_S` (default 1,800). A run
still queued after the deadline fails when the API next looks at it: a status request for it, or
any submission. Until then a worker that comes back may still take it. Only the API applies the
deadline, so it is set in `deploy/.env` for the API alone. The Funnel listener sends HSTS for one year; to
withdraw it, serve `max-age=0` over HTTPS for a while before removing the header. After a
deployment, check the headers against the loopback ports (no load):

```sh
python3 deploy/check_headers.py http://127.0.0.1:8180
python3 deploy/check_headers.py http://127.0.0.1:8181 --hsts
```

### Optional Cloudflare Tunnel

For an existing Cloudflare tunnel, set `CLOUDFLARE_TUNNEL_TOKEN` and use its HTTPS URL as
`WILDFIRE_PUBLIC_ORIGIN`. Configure its dashboard service URL as `http://caddy:80`.
The wrapper enables the Cloudflare service when the token is set. An existing
`WILDFIRE_DOMAIN` setting can be kept if it matches the HTTPS URL. When switching paths,
turn off the old ingress first. For Cloudflare, run `bash deploy/compose.sh stop cloudflared`
before clearing its token and any legacy `WILDFIRE_DOMAIN` setting. Apply the new configuration
with `bash deploy/compose.sh up -d`.

### Optional PostgreSQL publish for remote workers

Before setting `WILDFIRE_TAILNET_IP`, check `ip -4 -o address show dev tailscale0` for the
exact address. Docker can fail to start PostgreSQL if it restores the published port before
Linux assigns the address. Keep the variable empty for unattended recovery, or have the
maintainer guard Docker startup with a systemd dependency that waits for that exact IPv4
address on `tailscale0`. Service ordering after `tailscaled.service` alone can race address
assignment. To recover after a bind failure, wait for the address and run
`bash deploy/compose.sh up -d` again.

Use [Remote laptop worker](runbook.md#remote-laptop-worker) to provision the limited
PostgreSQL login and connect the Windows GPU worker. The
[Homelab GTX 1660 worker](runbook.md#homelab-gtx-1660-worker) uses the same login and
tailnet address from its systemd user service.

## Update and rollback

The maintainer creates a `v*` release tag on main through the existing release process.
Use a clean checkout and `bash deploy/update.sh <v-tag>`. The script fetches tags/main, refuses
non-tags, tags not reachable from main and tags without the deployment files, checks out the
exact tagged commit and builds the images **while the site keeps running** (a failed build puts
the previous checkout back), then stops API/CPU consumers, runs the migration and recreates
services. It never runs `down -v`. Rollback uses the same script with the previous tag;
additive migrations stay installed. Take a backup before updating. If the migration fails,
consumers remain stopped; fix the cause or rerun the previous known-good deployment tag. A native remote worker must be stopped
separately before a migration (T-024/T-047). Only tags containing these deployment files can
be deployed with this script. Test rollback on a scratch project before relying on a release.

## Backup and restore

`bash deploy/backup.sh` writes a private PostgreSQL custom-format compressed dump to
`deploy/backups/`, verifies its table of contents and atomically publishes it. It keeps the
last seven successful dumps. A failed dump cannot delete an older backup. Override the path
with `WILDFIRE_BACKUP_DIR` in the shell/cron environment. `run_outputs` **data** is excluded;
its schema and all request metadata remain. Keep a copy off the host. On a dedicated checkout,
add this user's cron entry (absolute checkout path, no secrets in the entry):

```cron
15 3 * * * cd /path/to/checkout && umask 077 && mkdir -p deploy/backups && bash deploy/backup.sh >> deploy/backups/cron.log 2>&1
```

Restore into a scratch database before touching the live one:

```sh
bash deploy/compose.sh exec -T postgres createdb -U wildfire wildfire_restore
bash deploy/compose.sh exec -T postgres pg_restore -U wildfire -d wildfire_restore --exit-on-error < deploy/backups/<backup>.dump
bash deploy/compose.sh exec -T postgres psql -U wildfire -d wildfire_restore -c 'SELECT count(*) FROM runs; SELECT count(*) FROM run_outputs;'
```

Compare the saved run count with the source count. Outputs should be zero. For a live restore,
stop API and **all** workers (including remote ones), restore into `wildfire_restore` as
above, then swap the names. The services always connect to the database called `wildfire`, so
no configuration changes. Close every other `psql` session on both databases first (a rename
needs a database with no open connections) and make sure no one-shot `migrate` is running.
Both renames run in one transaction, so a failure leaves the old name in place:

```sh
bash deploy/compose.sh stop api worker-cpu
bash deploy/compose.sh exec -T postgres psql -U wildfire -d postgres -v ON_ERROR_STOP=1   --single-transaction   -c 'ALTER DATABASE wildfire RENAME TO wildfire_old'   -c 'ALTER DATABASE wildfire_restore RENAME TO wildfire'
bash deploy/compose.sh run --rm migrate
```

Start the API and workers only after the migration succeeded.

Mark restored succeeded runs `expired` (their output data was deliberately excluded):

```sql
UPDATE runs SET state = 'expired' WHERE state = 'succeeded';
```

To go back, stop the services and swap the two names again. Drop `wildfire_old` only after
the restored stack was verified.

Do not promise old downloads after a metadata-only restore. Run migrations before restarting.
The original production database/volume is retained until the restored stack is verified.

## Health, logs, disk and secrets

Use `bash deploy/compose.sh ps`, `logs --tail 100 api worker-cpu caddy`, and
`exec -T postgres psql -U wildfire -d wildfire -c 'SELECT state,count(*) FROM runs GROUP BY state;'`.
Include `cloudflared` in the log command when using Cloudflare.
Check `df -h` and `docker system df`. Never prune other projects or remove arbitrary volumes.
The retention sweep removes stored outputs after 168 hours once T-045 is deployed. Private
request files and engine logs in the scratch volume also need a deliberate retention policy;
they are not deleted by the output sweep. The T-046 heartbeat/attempt limit must be deployed
before remote workers are enabled. Never manually requeue a run with a live lease.

To rotate the database password: stop consumers, use interactive `psql`'s `\password wildfire`
so the secret does not enter shell history, update `deploy/.env`, then recreate services with
`bash deploy/compose.sh up -d --force-recreate`. Changing `POSTGRES_PASSWORD` alone does not
change an existing PostgreSQL role. Rotate the tunnel token in Cloudflare's dashboard, update
only the host environment and recreate `cloudflared`. Never print Compose's expanded config,
container environment or secrets into shared logs. Remote worker credentials are T-024.

Only the maintainer runs the reboot check. From another machine outside the tailnet, confirm
the public `/v1/health` returns JSON before anyone logs in to the homelab. On the host, check
`tailscale funnel status` for the persisted HTTPS URL and loopback target, check
`bash deploy/compose.sh ps` for the worker and other services, and compare unrelated containers.
Docker's `unless-stopped` policy restores services that were running before the reboot, and
the Funnel `--bg` setting persists in `tailscaled`.

## Model versions and the rollout fence

ADR-0029 pins every run to the `model_version` in `config/spread_model.yaml` of the API that
accepted it. A worker starts a run only if its own config has the same version; the database
refuses any other start, whatever code the worker runs. Every worker also reports its version
and its landscapes each heartbeat, and the API refuses a new run (`503`) while no live worker
of its version serves its landscape.

- **See each worker's model:** `bash deploy/compose.sh exec -T postgres psql -X -U wildfire -d
  wildfire -c "SELECT model_version, last_seen_at FROM worker_models ORDER BY last_seen_at DESC"`.
- **When this change is deployed** (migration 0007):
  1. Runs queued or running at that moment are pinned to `0.3-provisional`, the model they
     were accepted for.
  2. Apply `deploy/sql/worker_role.sql` again (runbook, "Remote laptop worker", step 2), so
     that remote workers may write their reports. Without it they still compute, but the API
     cannot see them.
  3. Update the laptop and homelab GPU workers too. A worker on older code starts nothing
     any more: the database refuses its claims, and it logs `worker_loop_failed` with a
     growing pause until it is updated.
- **When a model version changes:**
  1. Update every worker (homelab and laptop) before or together with the API.
  2. Let the queue drain first: runs queued for the old version are taken only by workers
     still on the old version.
  3. Runs nobody can take fail after `WILDFIRE_QUEUED_DEADLINE_S`.
