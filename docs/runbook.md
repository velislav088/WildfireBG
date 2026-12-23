# Runbook

Operational steps for the demo and the hosted service.

## Docker hosting

For the local Compose stack, run `docker compose -f deploy/docker-compose.yml up -d --build`
from the repository root and open <http://127.0.0.1:8180>.

The hosted stack runs on the Linux homelab with Docker Engine 28 or later.
Copy [`deploy/.env.example`](../deploy/.env.example) to `deploy/.env`. Set
`POSTGRES_PASSWORD` to a random URL-safe password of at least 24 characters,
and set `WILDFIRE_PUBLIC_ORIGIN` to the HTTPS Tailscale Funnel URL with no
trailing slash. Keep `WILDFIRE_HTTP_BIND` on loopback and leave
`CLOUDFLARE_TUNNEL_TOKEN` empty for Funnel. Run `bash deploy/compose.sh up -d --build`.
Apply the [host firewall rules](deployment-operations.md#tailscale-funnel)
before enabling Funnel. Pass the configured `WILDFIRE_FUNNEL_PORT` to
`tailscale funnel --bg` (default 8181). Tailscale terminates HTTPS and forwards
requests to Caddy's loopback publish. The web build uses the page origin for
API requests. The operations guide also covers Cloudflare Tunnel.

Follow [deployment operations](deployment-operations.md) for the complete **first deploy**,
verified synthetic/Kresna landscape build and checksum recovery, Funnel setup,
**update and rollback** (`bash deploy/update.sh <v-tag>`), **backup and restore**
(`bash deploy/backup.sh`, seven compressed metadata dumps and a scratch restore),
**logs, queue depth and disk checks**, and **secret rotation**. The supported environment
and service boundaries are in [`deploy/README.md`](../deploy/README.md).

On the homelab, since 3 December 2026, the user crontab runs `bash deploy/backup.sh` from
`~/WildfireBG` daily at 03:15 (`15 3 * * *`, homelab local time), appending output to
`~/.local/state/wildfirebg/backup.log`. Check it with `crontab -l`, that log and
`ls deploy/backups`. The dumps are on the same disk; a copy is pulled to the laptop (below).

Backups: a daily cron at 03:15 on the homelab keeps seven dumps. The maintainer's laptop
pulls them with `scripts/dev/backup_pull.ps1` (scheduled task "WildfireBG backup pull" at
04:00 and at logon, keeps 14, log `pull.log` in the destination folder). Install it with
`powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File scripts/dev/backup_pull.ps1 install-task`
(`remove-task` removes it). The dumps hold run metadata: keep the folder private.

The maintainer enables Docker and `tailscaled` at boot. After reboot, run
`tailscale funnel status` and check `/v1/health` on the public HTTPS URL from outside the
tailnet. Leave the optional tailnet PostgreSQL bind disabled for unattended startup unless
the boot order is guarded as described in the operations guide. Record the TLS, two-client
rate-limit, reboot and first-deploy acceptance results in the checkpoint.

## Run the demo locally

The native demo starts a private, loopback-only PostgreSQL 16 cluster, the API,
a worker and Vite. It uses the CPU engine by default.

### Prerequisites, once per clean checkout

Use Git, Python 3.12 or later, Node 20 or later, Visual Studio 2026 C++ build tools
and the Windows SDK. Run the build commands in Developer PowerShell. PostgreSQL's official
[Windows download page](https://www.postgresql.org/download/windows/) links to
the binary ZIP archive; extract version 16 and note the directory containing
`pg_ctl.exe`, `initdb.exe` and `postgres.exe`. No Windows database service is needed.

From the repository root, select the installed Python version in the launcher
command below. The example uses Python 3.12.

```powershell
py -3.12 -m venv api/.venv
api/.venv/Scripts/python.exe -m pip install -e "api[dev]" cmake
Push-Location web
npm.cmd ci
Pop-Location
api/.venv/Scripts/cmake.exe -S sim -B sim/build -A x64 -DWILDFIRE_ENABLE_CUDA=OFF -DWILDFIRE_BUILD_TESTS=OFF '-DCMAKE_POLICY_VERSION_MINIMUM=3.5'
api/.venv/Scripts/cmake.exe --build sim/build --config Release --parallel
```

Create an uncommitted `.env` at the repository root with the directory of the
extracted PostgreSQL programs in `PG_BIN`. You can omit it if `pg_ctl` is on
PATH. Use plain `KEY=value` assignments. You can quote paths with spaces.
The launcher reads the file as data and uses its values before shell values.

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

From the repository root:

```powershell
./scripts/dev/demo.ps1 start
./scripts/dev/demo.ps1 status
Invoke-RestMethod http://127.0.0.1:8000/v1/health  # use the printed Health URL if the API port changed
```

If Windows PowerShell blocks the launcher, use
`powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File scripts/dev/demo.ps1 start`.
Use the same form with `status` or `stop` as needed.

Open the printed web URL (default <http://127.0.0.1:5173>) and choose **Open the map**.
Health must report
`status: ok`, `database: ok` and the built engine's version. Start generates the
seed-7 512x512 `synthetic-01` landscape unless an existing landscape root is configured, initializes PostgreSQL, applies migrations
and starts the API, worker and Vite. It uses the API virtual environment and
sets the web API URL and CORS origin to the printed addresses automatically.
`WILDFIRE_DATABASE_URL` is deliberately replaced for these owned processes so
the launcher cannot migrate or reset an existing external database.

The map frames the selected landscape and outlines its bounds. Choose a burnable
cell, set the wind and select **Run simulation**. The result shows burn probability
with a legend and opacity control. A run with an arrival-time raster also shows
the time control. OpenStreetMap base tiles require internet access.

```powershell
./scripts/dev/demo.ps1 stop -KeepData  # retain the private database, outputs and logs
./scripts/dev/demo.ps1 start          # resume with retained data
./scripts/dev/demo.ps1 stop           # stop owned processes and remove runtime data
./scripts/dev/demo.ps1 reset          # stop and remove runtime data even if retained earlier
```

Runtime files live under the ignored `runs/local-demo/` directory. The owner
marker and recorded process creation times guard stop and reset. The launcher
preserves externally configured landscapes and the engine build.

Missing prerequisites, busy ports and unreachable services produce a nonzero
exit. Startup logs go under `runs/local-demo/logs/`. On failed startup the
launcher prints the last log lines with secrets redacted, then removes the
owned runtime data. Use `status` to check a running stack.

### Add the Kresna tile (optional)

The real Kresna Gorge tile (512x512, 30 m, EPSG:32634) is built locally. Only its
`manifest.json` is in git. Build the rasters once from the repository root.
The downloads are cached in `data/cache/`:

```powershell
api/.venv/Scripts/python.exe -m pip install -r scripts/data/requirements.txt
api/.venv/Scripts/python.exe scripts/data/make_bulgaria_landscape.py --tile kresna --out data/landscapes/kresna
```

On Linux, use `api/.venv/bin/python` for both commands. `start` passes the
repository's `data/landscapes` to the API and worker as an extra
landscape root (`WILDFIRE_EXTRA_LANDSCAPES_DIRS`), so after a restart the Landscape
menu includes "Kresna Gorge". Choosing it recentres the map
on the tile. A tile without both `fuel.tif` and `elevation.tif` is skipped, so
without the build the API starts as before and lists only `synthetic-01`. To serve
tiles from elsewhere, set `WILDFIRE_EXTRA_LANDSCAPES_DIRS` in `.env`, with roots
separated by `;` on Windows and `:` on Linux.

### Record demo evidence (optional)

The [recorded local demo](demo/README.md) contains screenshots, run IDs and
timings collected with `scripts/dev/demo_evidence.py`. That script expects the
older image overlay. The current map at `/map` draws the result on a canvas.
For new evidence, follow the [manual smoke test](../web/README.md#manual-smoke-test-against-the-local-stack)
and save a screenshot and run ID.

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

Both entry points use `scripts/dev/local_stack.py` and the same ownership checks.
On Linux, `stop` removes local runtime data unless you pass `--keep-data`.

### Choose the engine device

Set `WILDFIRE_ENGINE_DEVICE=cpu`, `cuda` or `auto` in the local demo's root `.env`,
then stop/start the stack. For manually launched API/worker processes, export the
same policy to both. CPU is the default. Strict `cuda` never falls back: on a
machine or build without CUDA every run fails with `engine_error`.

For GPU runs, [build the engine with CUDA](../sim/README.md#cuda-build-optional).
On the Windows laptop, use CUDA Toolkit 13.x and build with Ninja
inside the MSVC environment, from `cmd`:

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

### Engine timeout per worker

`WILDFIRE_ENGINE_TIMEOUT_S` bounds each engine run (the API default is 120 s).
With model 0.4-calibrated a CPU run of the 1,000-step cap at 30 m/s takes about
215 s, and the longest run a GPU worker accepts takes about 135 s. The workers set:

| Worker | Where | `WILDFIRE_ENGINE_TIMEOUT_S` |
|---|---|---|
| Homelab CPU (`worker-cpu`) | `deploy/docker-compose.yml` | 240 |
| Local demo (CPU) | `scripts/dev/local_stack.py`, unless the root `.env` sets it | 240 |
| Homelab GTX 1660 | `deploy/worker/wildfirebg-worker.service` | 135 |
| Laptop RTX 5050 | `scripts/dev/remote_worker.py` | 135 |

A GPU worker that falls back to the CPU (`auto`) keeps its 135 s, so a long run
can time out there.

## Remote laptop worker

1. Sign in to Tailscale on the Windows laptop and join the home server's tailnet.
   Run `tailscale ping` with the server's private Tailscale hostname to check
   connectivity. Allow this laptop to reach port 5432
   in the tailnet policy. Publish PostgreSQL on the server's tailnet interface using
   the [deployment operations guide](deployment-operations.md#optional-postgresql-publish-for-remote-workers).
2. After the deployed stack's migrations succeed, provision the worker login from
   the server's checkout as the Compose database owner. Enter a new strong worker
   password at the hidden Bash prompt.

   ```bash
   read -rs -p 'Worker password: ' worker_password
   printf '\n'
   if [ -n "$worker_password" ]; then
     bash deploy/compose.sh exec -T postgres psql -X -U wildfire -d wildfire \
       -v "worker_password=$worker_password" -f - < deploy/sql/worker_role.sql
   fi
   unset worker_password
   ```

3. In the laptop checkout, use Python 3.12+ to create the API environment and build
   the [CUDA engine](#choose-the-engine-device) in `sim/build-cuda`.

   ```powershell
   python -m venv api/.venv
   api/.venv/Scripts/python.exe -m pip install -e "api[dev]"
   Copy-Item .env.worker.example .env.worker
   ```

   Set `WILDFIRE_DATABASE_URL` in the ignored `.env.worker` file. Use the
   `wildfire_worker` role, the private hostname and the worker password.
   Percent-encode reserved characters in the URI password. Set
   `WILDFIRE_ENGINE_BIN` if you need to point to a specific CUDA build.
   Keep the file private to the Windows account that launches the worker.

4. Place the verified `synthetic-01` and `kresna` directories from the deployed
   release under `data/landscapes` or set `WILDFIRE_LANDSCAPES_DIR` in `.env.worker`.
   Include `manifest.json`, `elevation.tif` and `fuel.tif` in each directory.
   The launcher checks the images against the checkout's pinned checksums. Follow
   [landscape build and recovery](deployment-operations.md#first-deploy) if a tile fails.
5. Plug in the laptop. In Windows power settings set sleep on mains power to
   **Never** for the demo. Keep the lid open or set its plugged-in action to **Do
   nothing**. Run `nvidia-smi` and confirm the RTX 5050 is visible.

From Windows PowerShell, run these commands in the checkout:

```powershell
.\scripts\dev\remote_worker.ps1 start -WhatIf
.\scripts\dev\remote_worker.ps1 start
.\scripts\dev\remote_worker.ps1 status
.\scripts\dev\remote_worker.ps1 stop
```

If the default Windows PowerShell execution policy blocks local scripts, run the
checkout launcher with `powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File`
followed by the script path and command.

`-WhatIf` checks local startup prerequisites. `start` also verifies PostgreSQL
access, then starts one worker named `laptop-rtx5050` with device policy `auto`
and zero claim delay. It also sets the public label `Laptop RTX 5050`
(`WILDFIRE_WORKER_PUBLIC_NAME`), the only name the cluster page shows; the internal name is
never published. Check a completed public run's `device` for
`cuda:NVIDIA GeForce RTX 5050 Laptop GPU`. An `engine_cpu_fallback` log entry
means the laptop used its CPU. `status` checks the saved process identity, probes
the queue with the worker login and tails `runs/remote-worker/worker.log`.
Per-attempt engine logs are in `runs/remote-worker/outputs/`. Use `stop` before
deployed migrations or when you are finished. If Wi-Fi drops or PostgreSQL is down,
the host can reclaim the run after its lease expires. The worker does not exit: it logs
`worker_loop_failed` and retries after 1 s, doubling to 15 s, then logs
`worker_loop_recovered`. A result that cannot be stored before its lease runs out is
dropped (`run_abandoned_locally`) and the run goes back to the queue. If the worker
process itself raises, the launcher restarts it after 10 s.

To start the worker after every Windows logon (power cut, reboot), run
`.\scripts\dev\remote_worker.ps1 install-task` once. It registers the scheduled task
`WildfireBG remote worker`, which runs `start` (a no-op if the worker already runs;
`start` no longer refuses while PostgreSQL is unreachable, the worker keeps retrying).
Remove it with `.\scripts\dev\remote_worker.ps1 remove-task`.

To rotate the password, stop workers using this login, rerun the same provisioning
command with a new password and update each worker's private configuration. Start
them again and confirm PostgreSQL is reachable with `status`.

The self-hosted runner `wildfirebg-rtx5050` shares the laptop GPU. Check GitHub
Actions for an active GPU job before a heavy demo, and keep GPU jobs out of the
demo window. Let active runs finish and stop the remote worker before a GPU CI job
if the public queue could submit more work to the laptop. Start it again after CI.

## Homelab GTX 1660 worker

The native worker runs as a systemd user service under the homelab operator's login.
Install it from the checkout at `~/WildfireBG`. It needs Python 3.12+ with `venv`,
CMake, a C++ compiler supported by the CUDA toolkit, and Ninja or Make. The NVIDIA
driver must see the GTX 1660 and the CUDA toolkit must be at `~/cuda-12.9`. The unit
sets its own CUDA `PATH` and `LD_LIBRARY_PATH`. The first install downloads Python
and CMake dependencies.

After migrating the Compose stack, [publish PostgreSQL on the homelab's tailnet
IPv4](deployment-operations.md#optional-postgresql-publish-for-remote-workers) and
[provision the `wildfire_worker` login](#remote-laptop-worker) using step 2.
The homelab worker connects to that same IPv4 on port 5432.

```bash
cd ~/WildfireBG
bash deploy/worker/install.sh
```

The installer creates the venv and builds the Release engine for `sm_75`. It
generates the synthetic rasters on first install and checks both landscapes
against the release manifests. It reuses Kresna rasters already in the checkout
under `data/landscapes/kresna`. If Kresna is missing or a checksum fails, copy
the two verified rasters from a host with the same release into the named
directory under `~/.local/state/wildfirebg/landscapes/`, then rerun. For Kresna,
substitute the source login, host and verified Kresna directory below.

```bash
tile="$HOME/.local/state/wildfirebg/landscapes/kresna"
mkdir -p "$tile"
scp '<source-user>@<source-host>:<verified-kresna-dir>/elevation.tif' \
    '<source-user>@<source-host>:<verified-kresna-dir>/fuel.tif' "$tile/"
```

The installer enables the user unit and creates
`~/.config/wildfirebg/worker.env` with mode 600 if it is missing. Edit that
private file in place. Replace the address with the IPv4 used for
`WILDFIRE_TAILNET_IP` and the password with the worker password. Percent-encode
any reserved characters in the URI password and keep the assignment on one line.

```bash
bash deploy/worker/install.sh --start
bash deploy/worker/install.sh --status
```

Check both statuses. The service should be `active (running)`, and the database
probe should say that PostgreSQL accepts the `wildfire_worker` login. The same
command shows the last 15 journal lines. Follow the journal live with
`journalctl --user -u wildfirebg-worker.service -f`. The worker may be quiet
when the queue is empty. On completion, look for `run_finished` with the run ID,
`worker: homelab-gtx1660`, `accepted: true`, and `code: null`. An
`engine_cpu_fallback` warning means the engine used the CPU. If PostgreSQL is
unavailable on startup, the worker exits on the first queue call. Systemd retries
after five seconds and keeps retrying as the tailnet and PostgreSQL come up.

### Verify the GPU and boot recovery

Stop the laptop worker and submit a public-site run. Check the run's
`GET /v1/runs/{id}` response for a `device` of
`cuda:NVIDIA GeForce GTX 1660` (the suffix is the device name reported by CUDA).
Record the run ID and device. Check that
`loginctl show-user "$(id -un)" -p Linger` reports `Linger=yes` and
`systemctl --user is-enabled wildfirebg-worker.service` reports `enabled`.
For startup before login, the maintainer can enable lingering with
`loginctl enable-linger` for the homelab worker account.
The maintainer reboots the homelab. From another machine, wait for the public
site and submit another run before anyone logs in to the homelab. Verify the GPU
result again. After logging in, use `--status` and
`journalctl --user -b -u wildfirebg-worker.service` to check this boot. If
PostgreSQL stays unavailable, use the
[tailnet bind recovery procedure](deployment-operations.md#optional-postgresql-publish-for-remote-workers).

For the power-loss check, interrupt the homelab after confirming it has claimed a
long run. Once the stack is back and the lease expires, a polling worker should
requeue the run for another attempt or record `engine_error` at the attempt
limit. Check the run state and the `run_requeued` or `run_abandoned` log entry
on the worker that handled the expired lease. Record what happened.

Measured on 3 December 2026: after a real homelab reboot the containers were healthy in about 24 s
and all three workers were online without human action; a real power cut with a run in flight was
not tested ([`docs/benchmarks/restart.md`](benchmarks/restart.md)).

### Update, rotate credentials, or remove the service

Let current runs finish and stop the native worker before deployed migrations
or an update. Pull the matching release in the worker checkout, rerun the
installer to refresh the package, engine, landscapes and unit, and restart
after the database migration succeeds.

```bash
systemctl --user stop wildfirebg-worker.service
git pull --ff-only
bash deploy/worker/install.sh
systemctl --user restart wildfirebg-worker.service
bash deploy/worker/install.sh --status
```

To rotate the shared worker password, stop both GPU workers. Repeat step 2 of
[Remote laptop worker](#remote-laptop-worker) with a new password. Edit the
private `worker.env` and the laptop's `.env.worker` if installed. Start the
workers again, then check both logins with their status commands.

To stop the homelab worker until its next start or boot, use
`systemctl --user stop wildfirebg-worker.service`. To stop it and remove its
boot registration, run `bash deploy/worker/install.sh --uninstall`. The
configuration, venv, engine build and landscape and run data stay in the
home directory for reuse.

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

### Laptop runner at logon (Windows)

The existing runner installation has a `start-wildfire-runner.cmd` helper that
loads the Visual Studio x64 environment and starts `run.cmd`. Keep CUDA, CMake and
Ninja available through that environment. The current-user scheduled task below
calls this helper at logon, without a password or elevation. It runs only while
that user is logged in. It does not register another runner or change its guard.

Install once in PowerShell as the user who owns the existing runner. Adjust
`$runnerDir` to the existing installation if necessary. First stop any manually
started listener while GitHub reports it idle; do not run both launch methods.

```powershell
$runnerDir = Join-Path $env:USERPROFILE 'actions-runner-wildfire'
$helper = Join-Path $runnerDir 'start-wildfire-runner.cmd'
$logFile = Join-Path $runnerDir 'runner-logon.log'
if (-not (Test-Path -LiteralPath $helper)) { throw 'Runner helper missing' }
$taskUser = [Security.Principal.WindowsIdentity]::GetCurrent().Name
$taskArgs = '-NoLogo -NoProfile -NonInteractive -WindowStyle Hidden -Command "& ''{0}'' >> ''{1}'' 2>&1; exit $LASTEXITCODE"' -f $helper, $logFile
$action = New-ScheduledTaskAction -Execute (Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe') -Argument $taskArgs -WorkingDirectory $runnerDir
$trigger = New-ScheduledTaskTrigger -AtLogOn -User $taskUser
$principal = New-ScheduledTaskPrincipal -UserId $taskUser -LogonType Interactive -RunLevel Limited
$settings = New-ScheduledTaskSettingsSet -MultipleInstances IgnoreNew -ExecutionTimeLimit ([TimeSpan]::Zero) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1)
Register-ScheduledTask -TaskName 'WildfireBG GPU runner' -Action $action -Trigger $trigger -Principal $principal -Settings $settings -Description 'Start the existing guarded WildfireBG runner at user logon. No credentials stored.'
Start-ScheduledTask -TaskName 'WildfireBG GPU runner'
```

The task launches hidden, has no running-time limit, and ignores an additional
start while already running. Battery transitions do not stop it; for CI builds,
keep the laptop connected to mains power. Sleep, logoff and shutdown still make
the runner unavailable. Do not use `-Force` to replace an existing task without
inspecting it first.

Check status and logs:

```powershell
Get-ScheduledTask -TaskName 'WildfireBG GPU runner'
Get-ScheduledTaskInfo -TaskName 'WildfireBG GPU runner'
gh api repos/velislav088/WildfireBG/actions/runners --jq '.runners[] | {name,status,busy}'
Get-Content -LiteralPath (Join-Path $runnerDir 'runner-logon.log') -Tail 40
```

`Running` and task result `267009` mean the long-running task is active, not that
GitHub has connected: confirm `wildfirebg-rtx5050` is `online` in the API response.
The helper output appends to `runner-logon.log`; detailed listener and job logs
are in `_diag/` under the runner installation. Rotate the append-only log while
the task is stopped if it grows large.

To stop, wait until `busy` is false, then run
`Stop-ScheduledTask -TaskName 'WildfireBG GPU runner'`. Confirm the listener has
exited and the GitHub API eventually reports offline before another launch.
Start again with `Start-ScheduledTask` above. To disable future logon starts,
use `Disable-ScheduledTask -TaskName 'WildfireBG GPU runner'`; to remove the
stopped task, use `Unregister-ScheduledTask -TaskName 'WildfireBG GPU runner'`.
None of these unregisters the runner itself.

Read `ACTIONS_RUNNER_HOOK_JOB_STARTED` from the runner's local `.env` and compare
`Get-FileHash -Algorithm SHA256` for that installed guard and the reviewed
`scripts/ci/gpu_runner_guard.ps1`. Hashes must match before accepting the setup;
do not print the rest of `.env` or any registration credentials.

Final acceptance requires a real reboot followed by this user's logon: without
a manual start, check the task, the new log timestamp and GitHub's online status.
A manual `Start-ScheduledTask` check alone does not prove the logon trigger.

## GTX 1660 (sm_75) check on Linux

`scripts/dev/gpu_check_sm75.sh` builds it for the GTX 1660, runs the GPU tests and the
CPU-versus-CUDA benchmark, and writes one result file. It needs no sudo.

Prerequisites on the Linux machine:

- NVIDIA driver with `nvidia-smi` working, and the CUDA toolkit 12.x or 13.x with `nvcc`
  (`/usr/local/cuda/bin` is added to `PATH` automatically when `nvcc` is not found).
- A C++ compiler that the installed `nvcc` supports (GCC), CMake 3.24 or newer
  (`pip install --user cmake` works without sudo), and `make` or `ninja`.
- Python 3.10 or newer with numpy. Without sudo:
  `python3 -m venv ~/wf-venv && ~/wf-venv/bin/pip install numpy && source ~/wf-venv/bin/activate`.
- Network for the clone and, on the first configure, for CMake to download the three pinned build
  dependencies (nlohmann/json, yaml-cpp, GoogleTest) from GitHub.

Run it from the repository root:

```sh
bash scripts/dev/gpu_check_sm75.sh --check-only   # prerequisites only, a few seconds
bash scripts/dev/gpu_check_sm75.sh                # build, GPU tests and benchmark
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
Run the check-only and full commands above. Retain `gpu-check-sm75-result.md`.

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

## Smoke script and uptime history (T-023)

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

## Deployment checks to record

- Record lease and attempt-limit recovery using the [power-loss check](#verify-the-gpu-and-boot-recovery).
- Use the [deployment health and logs checks](deployment-operations.md#health-logs-disk-and-secrets)
  to diagnose a public smoke check or outage.
