# T-014: Deployment with Docker Compose and Caddy

- **Status:** Implemented and tested in an isolated Compose project; draft PR pending T-046 and final acceptance. Public access still waits for M-20/M-22. **The host is the homelab, not a VM (ADR-0022)**
- **Owner:** agent:codex
- **Sprint:** 1
- **Depends on:** T-045 and T-046 for the merge only. The criteria that say "on the homelab" also need M-20 (the domain and the tunnel)
- **Linear issue:** WIL-39
- **Related ADRs:** ADR-0018, ADR-0019, ADR-0022
- **Branch:** `feat/T-014-deployment`

**Assignment, 12 November 2026.** Claude Code now writes T-045 and T-046, so that this task no
longer waits for them to start. `deploy/` and `api/` do not share files. Write the deployment
files now against ADR-0018, ADR-0019 and the variable names in the T-046 brief
(`WILDFIRE_WORKER_NAME`, `WILDFIRE_WORKER_CLAIM_DELAY_S`). Before the merge, rebase on `main`
with T-046 in it and run the image build and one local run through Compose.

**Host change, 12 November 2026 (ADR-0022).** The maintainer decided that the public site runs
on his home server (the homelab with the GTX 1660) and not on a rented VM, for now. Read
ADR-0022 before you write anything. What changes for this task:

- **The domain does not exist yet.** The maintainer has not confirmed the project's name and
  will not register a domain before he has (M-22). So the site goes up in two steps with the
  same files. Step one: the stack runs on the homelab and Caddy is published on the tailnet
  address only, on a port taken from a variable (other containers there use the common web
  ports). That completes every criterion that does not name the domain, and it is enough for
  T-024 and T-047. Step two: when `WILDFIRE_DOMAIN` and `CLOUDFLARE_TUNNEL_TOKEN` are set, the
  tunnel starts and the site is public. With them empty, `cloudflared` does not start and
  nothing is public. Write no domain name anywhere; `deploy/.env.example` uses `example.org`.

- **Public entry.** A `cloudflared` service in the Compose project runs a Cloudflare Tunnel
  (`tunnel run`, token from `CLOUDFLARE_TUNNEL_TOKEN`). The tunnel's public hostname points at
  `http://caddy:80`. Caddy serves plain HTTP and requests no certificate; Cloudflare ends HTTPS.
- **No published ports.** About ten unrelated containers on that machine publish ports on every
  interface, common web ports among them. The WildfireBG services publish nothing on the LAN or
  the public interface, so nothing can collide. Only PostgreSQL is published, and only on the tailnet
  address. Docker publishes past `ufw`, so do not rely on the firewall to hide a port.
- **Its own project.** Give the Compose project the name `wildfirebg` and a fixed subnet that the
  Docker networks already on that machine do not use (`docker network inspect` shows them). The
  subnet is a variable with a default, not a literal.
- **Client address.** Caddy trusts `cloudflared` on the Compose network and takes the client
  address from the header Cloudflare sets; the API trusts Caddy, as before. The rate-limit check
  in the criteria still applies.
- **No sudo.** Agents work on the homelab as the maintainer's user, who is in the `docker`
  group, without `sudo`. A step that needs `sudo` (the reboot test) goes to the maintainer.
- **One command anywhere.** The maintainer asked that the whole project start with one
  command. The same Compose files must also start on any machine with Docker, on localhost,
  with no domain and no tunnel token. See the new criterion.
- **Still host-neutral.** Nothing in the files names the homelab. A VM later takes the same
  files (ADR-0022, section 6).

Where the text below says "the VM", read "the homelab". `docs/deploy-handoff.md` and
`docs/architecture.md` describe the VM topology; bring them in line in this task.

## Goal

The app runs on a public HTTPS address, brought up with one command on the homelab, as decided
in ADR-0018 and ADR-0022. The homelab alone serves the whole site: web, API, PostgreSQL and one
CPU worker. `docs/deploy-handoff.md` has the topology and the configuration table.

## Scope

**In scope**

- `deploy/`: `docker-compose.yml`, `Dockerfile.api` (API and worker in one image, with the CPU
  engine built from `sim/`), `Dockerfile.web` (Caddy with the static web build), `Caddyfile`,
  `.env.example`, `update.sh`, `build-landscapes.sh`, `backup.sh`.
- `docs/runbook.md`: first deploy, update, rollback, backup and restore, logs, disk check,
  rotating secrets. Replace the matching lines of "Sections to complete".
- `docs/architecture.md`: the deployment diagram.
- `.github/workflows/ci.yml`: a job that builds the images.

**Out of scope**

- Creating the VM, the domain or the tailnet (M-20). Creating accounts or buying anything.
- Remote GPU workers (T-024, T-047). The smoke test and the uptime watch (T-023).
- Any `api/` behaviour change. If the Compose setup needs one, stop and open an issue.
- Secrets, addresses or the domain name in git.

## Acceptance criteria

- [x] `deploy/docker-compose.yml` defines `postgres` (PostgreSQL 16, named volume), `migrate` (one-shot, `python -m wildfirebg_api.queue`), `api`, `worker-cpu` (`WILDFIRE_ENGINE_DEVICE=cpu`, `WILDFIRE_WORKER_CLAIM_DELAY_S=3`, `WILDFIRE_WORKER_NAME=host-cpu`), `caddy` and `cloudflared` (it starts only when `CLOUDFLARE_TUNNEL_TOKEN` is set). Every long-running service has `restart: unless-stopped` and a health check. `api` and `worker-cpu` start only after `migrate` succeeded.
- [ ] Caddy serves the web build at `/` (answering unknown paths with `index.html`, for the home page and `/map` of T-058) and proxies `/v1/*` to the API on the same origin, over plain HTTP behind the tunnel (ADR-0022, section 3). No service publishes a port on the LAN or the public interface. The web build uses that same origin as its API base. `WILDFIRE_CORS_ORIGINS` is the public origin, `WILDFIRE_ENV=production`, and `WILDFIRE_TRUSTED_PROXIES` is Caddy's address on a fixed Compose subnet, so the rate limit sees the real client address (a check shows two clients are limited separately).
- [ ] PostgreSQL is published only on the address in `WILDFIRE_TAILNET_IP`, never on the public interface. With that variable empty it is not published at all.
- [x] `deploy/build-landscapes.sh` builds `synthetic-01` and `kresna` with the scripts in `scripts/data/` into a directory mounted read-only into `api` and `worker-cpu`, then compares each raster's SHA-256 with the committed `manifest.json` and exits non-zero on a mismatch. The runbook says what to do on a mismatch (copy the rasters from a host where they verify).
- [ ] `deploy/update.sh <tag>` checks out the tag, builds the images, runs the migration and restarts the services. Running it with the previous tag is the rollback. It refuses a ref that is not a tag on `main`.
- [x] `deploy/backup.sh` writes a compressed `pg_dump` without the `run_outputs` data, keeps the last 7, and the runbook shows the cron line and a tested restore.
- [x] No secret is in git. `deploy/.env.example` lists every variable with a safe placeholder and a one-line meaning. The limits keep the defaults (ADR-0018, section 6).
- [x] From a fresh clone on any machine with Docker, one documented command starts the whole project on localhost with `synthetic-01`, without a domain or a tunnel token. The README's quick start shows that command.
- [ ] `docker compose up -d` on the homelab, with the token from M-20, gives a working site on the domain with a valid certificate: a run on `synthetic-01` and a run on `kresna` succeed in the browser. The run ids go in the checkpoint.
- [ ] After a reboot of the homelab the site is back without a manual step (the maintainer runs `sudo reboot`; agents do not use `sudo` there). The unrelated containers on the machine are untouched: `docker ps` lists the same ones before and after the first deploy.
- [x] CI has a job that builds both images on pull requests that touch `deploy/`, `api/`, `sim/` or `web/`. CI is green.
- [ ] The maintainer followed the runbook's "first deploy" once from scratch; what failed was fixed.

## How to test

- In CI: `docker build -f deploy/Dockerfile.api .` and `docker build -f deploy/Dockerfile.web .`,
  then `docker compose -f deploy/docker-compose.yml config` with the example environment.
- On the homelab (over the tailnet, `ssh velislav@homelab`): the runbook's "first deploy", then
  `curl -fsS https://<domain>/v1/health`, then one run per landscape in the browser.
- Rate limit behind the proxy: two requests with different client addresses must count
  separately; one way is to compare `client_address` of two runs submitted from two networks.
- Reboot test: `sudo reboot`, wait, `curl` the health route.
- Restore test: `backup.sh`, then restore into a scratch database and count the rows of `runs`.

## Notes for the agent

- **If M-20 is not done.** It is deliberately not a formal blocker in Linear. Write the files, get
  the image build green in CI and open the PR. Then comment on the Linear issue with what is
  waiting, leave it In Progress, and write the T-023 script against the local stack meanwhile.

- **Images.** `Dockerfile.api` is multi-stage: a build stage compiles `wildfire-sim` from `sim/`
  with CMake in Release mode (CPU only, no CUDA); the final stage is `python:3.12-slim` with the
  API package (`pip install ./api`), the binary, and `config/spread_model.yaml`. One image, two
  commands: `uvicorn wildfirebg_api.main:app --host 0.0.0.0 --port 8000 --no-proxy-headers` and
  `python -m wildfirebg_api.worker`. The API needs the binary too: its health route calls
  `wildfire-sim --version`.
- **Web build.** `Dockerfile.web` builds with Node 20 (`npm ci && npm run build`) and copies
  `dist/` into a `caddy:2` image. With `VITE_API_BASE_URL` unset the app runs on an in-memory
  mock (`web/README.md`); the production build must set it to the public origin. Pass it as a
  build argument taken from `WILDFIRE_DOMAIN`.
- **Landscapes.** Both the API and the worker read `WILDFIRE_LANDSCAPES_DIR`. Put `synthetic-01`
  and `kresna` side by side in one directory. The generators need the packages in
  `scripts/data/requirements.txt` and network access for Kresna (about 45 MB, cached in
  `data/cache/`). Run them in a one-off container so the VM needs no Python of its own. Manifest
  format: `"checksums": {"elevation.tif": ..., "fuel.tif": ...}`. A rebuild on Linux may differ
  from the committed checksums, which were produced on Windows (`scripts/data/README.md`). The
  script must detect that, not hide it. Never edit a manifest to fit.
- **Database roles.** The Compose services use the owner role `wildfire`. The limited role for
  remote workers is T-024.
- **Tailnet address.** Use Compose's port syntax with an address:
  `"${WILDFIRE_TAILNET_IP}:5432:5432"`, guarded so that an empty variable publishes nothing
  (for example a Compose profile or an override file for the tailnet port).
- **Tags.** `update.sh` accepts only a tag reachable from `origin/main`
  (`git merge-base --is-ancestor`). Releases are cut by the existing `release.yml` when a `v*`
  tag is pushed; the maintainer pushes tags.
- **Docker on your machine.** It was not available on Codex's laptop on 9 November. Build in CI
  and verify on the VM.
- **What you must not write down.** The tunnel token, the homelab's addresses and every password
  are on the homelab only. The repository gets placeholders only.

## Done when

Definition of done holds, the criteria above are met, the public address is posted as a comment
on the Linear issue, and the checkpoint names the next task (T-023).

## Validation, 13 November 2026

Implementation and evidence: `checkpoints/2026-11-13-codex-T-014-deployment.md`.
The checked criteria describe verified configuration/local behavior, not public deployment.
Tag update/rollback still needs a real release-tag exercise. T-046 is not merged: CPU claim
delay and heartbeat variables are configured but their behavior awaits that task.
Public certificate/browser, reboot and maintainer-runbook checks remain open.
