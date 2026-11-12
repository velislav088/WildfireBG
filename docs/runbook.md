# Runbook

Operational steps for the demo and the hosted service. Filled in during Sprint 2.

## Run the demo locally

The demo uses a private, loopback-only PostgreSQL 16 cluster and the CPU engine.
Docker Desktop is installed on the verified laptop but its daemon is unavailable,
so the verified route is portable PostgreSQL. No existing database is reused.

### Prerequisites, once per clean checkout

Windows 11: Git, Python 3.12+, Node 20+, Visual Studio's C++ build tools and Windows
SDK. Run the build commands in Developer PowerShell. PostgreSQL's official
[Windows download page](https://www.postgresql.org/download/windows/) links to
the binary ZIP archive; extract version 16 and note the directory containing
`pg_ctl.exe`, `initdb.exe` and `postgres.exe`. No Windows database service is needed.

From the repository root:

```powershell
python -m venv api/.venv
api/.venv/Scripts/python.exe -m pip install -e "api[dev]" cmake
Push-Location web
npm ci
Pop-Location
api/.venv/Scripts/cmake.exe -S sim -B sim/build -A x64 -DWILDFIRE_ENABLE_CUDA=OFF -DWILDFIRE_BUILD_TESTS=OFF '-DCMAKE_POLICY_VERSION_MINIMUM=3.5'
api/.venv/Scripts/cmake.exe --build sim/build --config Release --parallel
```

Create an uncommitted `.env` at the repository root with your extracted PostgreSQL
path. Use plain `KEY=value` assignments; quotes around paths with spaces are allowed.
This file is parsed as data, never executed. Its values override the ambient shell.

```dotenv
PG_BIN=C:/tools/pgsql/bin
# Optional; otherwise sim/build/Release/wildfire-sim.exe is found automatically.
# WILDFIRE_ENGINE_BIN=C:/path/to/built/wildfire-sim.exe
# Optional existing root containing synthetic-01 (512x512, both rasters + manifest).
# WILDFIRE_LANDSCAPES_DIR=C:/path/to/landscapes
# Optional extra roots; default is the repository data/landscapes (Kresna tile).
# WILDFIRE_EXTRA_LANDSCAPES_DIRS=C:/path/to/more/landscapes
# Optional engine device: cpu (default), cuda (strict) or auto (CUDA, else CPU).
# WILDFIRE_ENGINE_DEVICE=cpu
# Change these if another application already owns the defaults.
WILDFIRE_API_PORT=8000
WILDFIRE_WEB_PORT=5173
WILDFIRE_DEMO_DB_PORT=5433
```

### Start, check, stop and reset

```powershell
./scripts/dev/demo.ps1 start
./scripts/dev/demo.ps1 status
Invoke-RestMethod http://127.0.0.1:8000/v1/health  # use the printed Health URL if the API port changed
```

Open the printed URL (default http://127.0.0.1:5173). Health must report
`status: ok`, `database: ok` and the built engine's version. Start generates the
seed-7 512x512 `synthetic-01` landscape unless an existing landscape root is configured, initializes PostgreSQL, applies migrations
and starts the API, worker and Vite. It uses the API virtual environment and
sets the web API URL and CORS origin to the printed addresses automatically.
`WILDFIRE_DATABASE_URL` is deliberately replaced for these owned processes so
the launcher cannot migrate or reset an existing external database.

The synthetic tile is artificial terrain near 41.91 N, 24.68 E. The map centres
on the selected landscape; click a burnable cell, set wind and run. The CPU result appears as
burn probability with legend and opacity control. This is an educational,
unvalidated estimate. Landscape bounds in the interface are a separate task.

### Add the Kresna tile (optional)

The real Kresna Gorge tile (512x512, 30 m, EPSG:32634) is built locally. Only its
`manifest.json` is in git. Build the rasters once into the repository, about 45 MB
of downloads, cached in `data/cache/`:

```powershell
api/.venv/Scripts/python -m pip install -r scripts/data/requirements.txt
api/.venv/Scripts/python scripts/data/make_bulgaria_landscape.py --tile kresna --out data/landscapes/kresna
```

`start` passes the repository's `data/landscapes` to the API and worker as an extra
landscape root (`WILDFIRE_EXTRA_LANDSCAPES_DIRS`), so after a restart the Landscape
menu lists "Kresna Gorge" after the synthetic tile. Choosing it recentres the map
on the tile. A tile without both `fuel.tif` and `elevation.tif` is skipped, so
without the build the API starts as before and lists only `synthetic-01`. To serve
tiles from elsewhere, set `WILDFIRE_EXTRA_LANDSCAPES_DIRS` in `.env`, with roots
separated by `;` on Windows and `:` on Linux.

### Record demo evidence (optional)

`scripts/dev/demo_evidence.py` drives a running stack with Playwright and records
run ids, timings and screenshots. Install its tools in a separate environment, not
the API one: `pip install playwright rasterio pyproj` and
`python -m playwright install chromium`. Usage is in the script's docstring.
The recorded M-07 results are in `docs/demo/README.md`.

```powershell
./scripts/dev/demo.ps1 stop             # stop owned processes and remove their data
./scripts/dev/demo.ps1 start
./scripts/dev/demo.ps1 stop -KeepData   # retain the private database, outputs and logs
./scripts/dev/demo.ps1 start            # resume retained data
./scripts/dev/demo.ps1 reset            # stop, then remove all owned runtime data
```

Runtime files live only under ignored `runs/local-demo/`, with an owner marker.
Stop/reset check process creation times to avoid killing a reused PID, recover
owned orphan children, and refuse unmarked directories or paths outside the
checkout. An explicitly configured external landscape and the engine build are
prerequisites, so they are never deleted. `reset` ignores `-KeepData`.

Missing engine/dependencies, busy ports and unreachable services produce a nonzero
exit and a clear error. During startup, logs are under `runs/local-demo/logs/`.
On failed startup the error includes their last lines before owned runtime data
is removed. Secrets are redacted from this diagnostic output. Use `status` to
check a running stack; reset is safe to repeat when it is already stopped.

### Linux entry point

Use a normal user, Python 3.12+ with venv support, Node 20+, CMake/C++ tools and
native PostgreSQL 16. The [official Ubuntu instructions](https://www.postgresql.org/download/linux/ubuntu/)
describe installing the desired major version. Do not run initdb as root.

```sh
python3 -m venv api/.venv
api/.venv/bin/python -m pip install -e 'api[dev]'
(cd web && npm ci)
cmake -S sim -B sim/build -DCMAKE_BUILD_TYPE=Release -DWILDFIRE_ENABLE_CUDA=OFF -DWILDFIRE_BUILD_TESTS=OFF -DCMAKE_POLICY_VERSION_MINIMUM=3.5
cmake --build sim/build --parallel
# In .env set PG_BIN=/usr/lib/postgresql/16/bin if those tools are not on PATH.
bash scripts/dev/demo.sh start
bash scripts/dev/demo.sh status
bash scripts/dev/demo.sh stop --keep-data
bash scripts/dev/demo.sh reset
```

Both entry points use the same runner and ownership checks. Full-stack acceptance
is verified on Windows; Linux shell syntax and shared runner tests are checked
separately. Production deployment is T-014 and is not part of these commands.

### Choose the engine device

Set `WILDFIRE_ENGINE_DEVICE=cpu`, `cuda` or `auto` in the local demo's root `.env`,
then stop/start the stack. For manually launched API/worker processes, export the
same policy to both. CPU is the default. Strict `cuda` never falls back: on a
machine or build without CUDA every run fails with `engine_error`.

`cuda` and `auto` need an engine built with CUDA (Toolkit 13.x; see `sim/README.md`).
On the Windows laptop the Visual Studio generator cannot enable CUDA, so build with
Ninja inside the MSVC environment, from `cmd`:

```bat
call "C:\Program Files\Microsoft Visual Studio\18\Community\VC\Auxiliary\Build\vcvars64.bat"
cmake -S sim -B sim/build-cuda -G Ninja -DWILDFIRE_ENABLE_CUDA=ON -DCMAKE_CUDA_ARCHITECTURES="75;120" -DCMAKE_BUILD_TYPE=Release
cmake --build sim/build-cuda --parallel
```

Then point the stack at that build in `.env`, because `start` otherwise finds the
CPU build first:

```dotenv
WILDFIRE_ENGINE_DEVICE=auto
WILDFIRE_ENGINE_BIN=C:/path/to/checkout/sim/build-cuda/wildfire-sim.exe
```

`auto` tries CUDA, then retries CPU only when the engine's structured exit-5 error
reports no CUDA device or an engine built without CUDA support. The private engine
log retains both attempts and the worker emits an `engine_cpu_fallback` warning.
Both attempts share `WILDFIRE_ENGINE_TIMEOUT_S`; other CUDA failures remain
`engine_error` and should be investigated in the private log.

Health's optional `engine_device` shows the configured policy. A succeeded run's
optional `device` shows its actual manifest value (`cpu` or `cuda:<name>`), so
an auto fallback is visible without exposing private engine diagnostics.

## GPU tests in CI

The `gpu` job in `.github/workflows/ci.yml` builds the CUDA target and runs the
`gpu` test label on the maintainer's self-hosted runner (labels `self-hosted`,
`gpu-sm120`). GitHub-hosted runners have no GPU.

The job runs on a push to `main` that changes an engine input, and never on pull
requests. Engine inputs are `sim/`, `config/`, `scripts/data/`, the runner guard in
`scripts/ci/` and the landscape `manifest.json` files under `data/`. The
`repo-checks` job decides this in its step "Detect engine input changes" and prints
the decision, on pull requests as well. If the changed files cannot be determined,
the job runs. A failed GPU test fails main CI.

Pushes that change only documentation, `api/`, `web/` or `agents/` skip the job, so
they do not need the laptop. Before merging a pull request whose `repo-checks` log
says `Engine inputs changed ...: true`, check that the runner is online
(`gh api repos/velislav088/WildfireBG/actions/runners`). If it is offline, hold the
merge and ask the maintainer to plug in the laptop and start the runner: an offline
runner leaves the job queued and `main` not green. A change to the `gpu` job itself
in `.github/workflows/ci.yml` does not trigger the job; it is checked by the next
push that changes an engine input, so say so in that pull request.

On Windows, launch the runner from a Visual Studio x64 developer environment with
CUDA, CMake and Ninja on PATH. CI installs Python and numpy for the generated test
landscape, builds with Ninja in Release mode for architecture 120, then runs
`ctest -L gpu --output-on-failure --no-tests=error`. Use a dedicated checkout/build
folder managed by the runner. Do not register a second runner for the same GPU.

Install a reviewed copy of `scripts/ci/gpu_runner_guard.ps1` outside both the checkout
and runner application directory. Set `ACTIONS_RUNNER_HOOK_JOB_STARTED` in the runner's
local `.env` to that copy's absolute path, then restart the listener. The hook rejects
all events except this repository's main pushes before workflow steps; the workflow
condition alone cannot defend against a fork changing its workflow. Keep the installed
hook outside checkout updates. Never store runner credentials in the repository.

The Windows guard assumes the default `<runner>/_work/<repository>` workspace
layout. On rejection or unreadable/malformed event data it terminates the worker
from that exact installation and waits for exit. A nonzero hook exit alone is
insufficient: later `if: always()` steps can otherwise execute. Keep this hard
abort when adapting a guard for the homelab. A local Worker harness checks that
accepted main pushes continue and rejected events cannot write a follow-up marker;
the Windows GPU job runs this regression without executing any fork workflow.

## GTX 1660 (sm_75) check on Linux

The CUDA engine is built for `sm_75` but has only run on the RTX 5050 (`sm_120`).
`scripts/dev/gpu_check_sm75.sh` builds it for the GTX 1660, runs the GPU tests and the
CPU-versus-CUDA benchmark, and writes one file to paste back. It needs no sudo.

Prerequisites on the Linux machine:

- NVIDIA driver with `nvidia-smi` working, and the CUDA toolkit 12.x or 13.x with `nvcc`
  (`/usr/local/cuda/bin` is added to `PATH` automatically when `nvcc` is not found).
- A C++ compiler that the installed `nvcc` supports (GCC), CMake 3.24 or newer
  (`pip install --user cmake` works without sudo), and `make` or `ninja`.
- Python 3.10 or newer with numpy. Without sudo:
  `python3 -m venv ~/wf-venv && ~/wf-venv/bin/pip install numpy && source ~/wf-venv/bin/activate`.
- Network for the clone and, on the first configure, for CMake to download the three pinned build
  dependencies (nlohmann/json, yaml-cpp, GoogleTest) from GitHub.

Run it from a fresh clone. Clone while the repository is public, or with credentials after it is
private:

```sh
git clone https://github.com/velislav088/WildfireBG.git && cd WildfireBG
bash scripts/dev/gpu_check_sm75.sh --check-only   # prerequisites only, a few seconds
bash scripts/dev/gpu_check_sm75.sh                # build, GPU tests, benchmark: about 10-20 min
```

Missing prerequisites stop the script with a `MISSING:` line that says what to install. A failed
step prints the last 40 lines of its log. Full logs are in `sim/build-sm75/check-logs/`.

**What to paste back:** the whole of `gpu-check-sm75-result.md` from the repository root
(git-ignored). It has the GPU, driver and CUDA version, the GPU test summary, the largest CPU–GPU
difference with a PASS or FAIL against the 0.01 tolerance, and the speed table. The Kresna equivalence
scenario is reported as skipped unless the tile was built; that is expected. If the summary says FAIL
or the tests failed, paste the file and the failing log anyway, and change nothing: the engine is
investigated first.

### Homelab runner (after access and the sm75 check pass)

From the laptop, check `tailscale status`, `tailscale ping <existing-host>` and
`ssh -o BatchMode=yes <existing-ssh-host> true`. `NoState` or an absent peer means
the tailnet is not ready; restore the existing login/host configuration first.
Use the clone and check-only/full commands above; retain `gpu-check-sm75-result.md`.

On the homelab, follow GitHub's Linux x64 self-hosted runner registration commands
for this repository, in a dedicated directory outside the clone. Verify the release
checksum. Name it `wildfirebg-gtx1660`, add label `gpu-sm75`, and use a short-lived
registration token only in the local process. Never paste credentials into git or
comments. Launch with CUDA, compiler, CMake and the numpy Python environment on PATH.

Keep its CI job optional and separate from required sm120 checks. While the repo
is public, allow only pushes to main and manual runs from main. Once private,
repository-branch pushes may be allowed explicitly. Never accept pull requests or
fork refs. Install a reviewed job-start event allowlist outside both the checkout
and runner application directory before starting the listener; check repository,
event and ref in both default variables and event payload, like the laptop guard.
Require actual GPU tests (`ctest -L gpu --no-tests=error`), and upload the sm75 result.
No homelab runner is registered until access and the real hardware check succeed.

## The site is down

The public host is the homelab behind Cloudflare Tunnel (ADR-0022). HTTPS certificates
are Cloudflare's. First establish whether the home server/power/internet is available;
the site depends on all three. A competing container can exhaust disk or memory even when
WildfireBG itself is unchanged. Leave unrelated containers alone while diagnosing.

Use this order:

1. **DNS:** from another network, resolve the configured hostname (`nslookup <hostname>`).
   Check the nameservers and tunnel hostname in Cloudflare. Keep the actual name in host
   configuration and the repository variable, not source code.
2. **Certificate:** check the browser certificate and `curl -I https://<hostname>` without
   disabling verification. Check Cloudflare edge/certificate status and the tunnel's route
   (`http://caddy:80`); Caddy does not issue certificates in this topology.
3. **Services:** SSH over the tailnet, then inspect this project's `docker compose ps`
   (use `bash deploy/compose.sh ps` once T-014 is deployed). Confirm Docker and the host are up.
4. **Logs:** inspect API, Caddy, tunnel and CPU-worker logs with `logs --tail 100`. Look for
   tunnel disconnects, unavailable dependencies and failed runs. Do not paste environment
   dumps, tokens, passwords or full expanded Compose configuration into an issue.
5. **Disk/memory:** `df -h`, `free -h`, `docker system df`. Check whether another container
   filled the shared host. Do not run global prune or remove unrelated data/containers.
6. **Database:** check PostgreSQL health and queue counts grouped by state. Restore only
   after preserving the existing database; follow the T-014 metadata-backup instructions.
7. **Workers:** inspect worker logs and T-046 lease/attempt state. Confirm at least the CPU
   fallback is alive and the landscape hashes verify. Do not requeue a live lease manually.
8. **Fallback:** use the local native stack and `docs/demo.md`, then the backup video if
   home connectivity cannot be restored before judging. Record the outage and recovery.

### Smoke script and uptime history (T-023)

```sh
python scripts/smoke.py <base-url>
# Native launcher has separate web/API ports:
python scripts/smoke.py http://127.0.0.1:8000 --web-url http://127.0.0.1:5173
python -m unittest scripts/test_smoke.py -v
```

The script checks health, both landscapes, a 50-member/100-step synthetic run (120-second
deadline), a real TIFF signature/size and the web application root. Every invocation uses
a fresh idempotency key and the normal client submission budget. Twice per hour is safe
under the default 30/hour limit; repeated manual checks share their client's budget.
No error response body, credential or full URL is printed.

After public deployment, the maintainer sets repository Actions variable `PUBLIC_BASE_URL`
to the public HTTPS origin, then dispatches `.github/workflows/uptime.yml` manually. With
it unset the workflow prints a clear skip message. Schedules run only from the default
branch; the watch uses GitHub-hosted Ubuntu, never the GPU runner. Each configured run
uploads its sanitized result for 30 days; GitHub also retains the workflow run history.

In GitHub, open **Settings → Notifications → Actions**, enable failed-workflow e-mail
notifications and verify the selected e-mail address. A failed workflow is red even if mail
is disabled; mail delivery itself still needs an operator check. The scheduled workflow
notifies its schedule's last editor (commits use the maintainer account).

List failures and their logs without exposing configuration:

```sh
gh run list --repo velislav088/WildfireBG --workflow uptime.yml --status failure --limit 100
gh run view <run-id> --repo velislav088/WildfireBG --log-failed
```

On 24 November, use the run timestamps and the outage record to review the homelab host
decision. A 30-minute schedule detects an outage at sample times; it cannot measure exact
downtime between checks, and GitHub may delay scheduled jobs. Record known outage start/end
times separately. Remove this tournament-only schedule **after 4 December 2026**, tracked by
the Backlog removal issue recorded in the T-023 checkpoint. The phone-network smoke run,
notification delivery and a green scheduled public run remain acceptance checks.

## Sections to complete

- Start the worker on the maintainer's laptop (ADR-0010).
- Start the API and database (Docker Compose, ADR-0011, once approved).
- Check health and queue depth.
- Recover from a stuck run (lease expiry, manual requeue).
- Rotate environment secrets.
