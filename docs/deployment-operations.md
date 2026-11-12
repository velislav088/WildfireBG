# Deployment operations (T-014)

This page supplements [the runbook](runbook.md#docker-hosting). Run commands from the repository
root on Linux with Docker/Compose v2.24+, Bash, GNU coreutils and Git. Never use sudo or change
unrelated containers on the homelab. Public launch waits for the maintainer's domain and tunnel.

## First deploy

1. Inventory `docker ps` and `docker network inspect $(docker network ls -q)` locally on the
   host. Keep the private output on the host; never commit its addresses. Select an unused
   Compose subnet and host HTTP port. The defaults are placeholders/configuration, not
   allocations for another machine.
2. Clone into a dedicated directory. Copy `deploy/.env.example` to `deploy/.env`, restrict it
   with `chmod 600 deploy/.env`, and set a random URL-safe database password (24+ characters).
   Set the HTTP bind to the host's tailnet IPv4 and the origin to its HTTP URL with port.
   Set the tailnet database address only if a remote worker needs it. Keep domain/token empty.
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
5. Restart API/worker after adding Kresna: `bash deploy/compose.sh restart api worker-cpu`.
   Open the configured URL, submit one run per landscape, verify the overlay and record IDs.
   `bash deploy/compose.sh exec -T api python deploy/check_stack.py` independently checks
   health, SPA fallback, real runs and both downloads for every installed landscape.
6. Compare the original unrelated container IDs/start times/ports with `docker ps` afterwards.
   Ask the maintainer to repeat these instructions from scratch. Record failures and fixes.

### Public access later

After the name/domain decision and tunnel setup, set `WILDFIRE_DOMAIN`,
`CLOUDFLARE_TUNNEL_TOKEN` and `WILDFIRE_PUBLIC_ORIGIN=https://` plus the configured domain in
`deploy/.env`. Configure the tunnel hostname's service URL as `http://caddy:80`.
Run `bash deploy/compose.sh up -d --build`. The wrapper validates the pair and enables the
public profile. Caddy stays HTTP inside the project. Check the browser's certificate and run
both landscapes again from the public origin. A real check from two independent clients must
confirm separate rate-limit budgets. To disable public access, first run
`bash deploy/compose.sh stop cloudflared`, then clear **both** domain and token, restore the
tailnet web origin, and rebuild. Clearing a token alone does not stop an existing container.

## Update and rollback

The maintainer creates a `v*` release tag on main through the existing release process.
Use a clean checkout and `bash deploy/update.sh <v-tag>`. The script fetches tags/main, refuses
non-tags and tags not reachable from main, stops API/CPU consumers, checks out the exact tagged
commit, builds images, runs migration and recreates services. It never runs `down -v`.
Rollback uses the same script with the previous tag; additive migrations stay installed.
Take a backup before updating. If a build/migration fails, consumers remain stopped; fix the
cause or rerun the previous known-good deployment tag. A native remote worker must be stopped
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
15 3 * * * cd /path/to/checkout && bash deploy/backup.sh >> deploy/backups/cron.log 2>&1
```

Restore into a scratch database before touching the live one:

```sh
bash deploy/compose.sh exec -T postgres createdb -U wildfire wildfire_restore
bash deploy/compose.sh exec -T postgres pg_restore -U wildfire -d wildfire_restore --exit-on-error < deploy/backups/<backup>.dump
bash deploy/compose.sh exec -T postgres psql -U wildfire -d wildfire_restore -c 'SELECT count(*) FROM runs; SELECT count(*) FROM run_outputs;'
```

Compare the saved run count with the source count. Outputs should be zero. For a live restore,
stop API and **all** workers, preserve the old database, restore into a new database, then
switch the connection under operator control. Mark restored succeeded runs `expired` (their
output data was deliberately excluded):

```sql
UPDATE runs SET state = 'expired' WHERE state = 'succeeded';
```

Do not promise old downloads after a metadata-only restore. Run migrations before restarting.
The original production database/volume is retained until the restored stack is verified.

## Health, logs, disk and secrets

Use `bash deploy/compose.sh ps`, `logs --tail 100 api worker-cpu caddy cloudflared`, and
`exec -T postgres psql -U wildfire -d wildfire -c 'SELECT state,count(*) FROM runs GROUP BY state;'`.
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

Only the maintainer runs the reboot check. After reboot, check health from another machine,
confirm the tunnel and worker recover and compare unrelated containers. Restart policies
handle exited services, but Docker itself must already be configured to start on host boot.
