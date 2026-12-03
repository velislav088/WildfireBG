# Queue under load and worker takeover

Measured proof of "distributed" on the deployed stack: how the queue behaves under load, and what
happens when a worker dies in the middle of a run. Task T-038 (Linear WIL-70). Measured on
2 December 2026 against the public stack. Raw data is in
[`data/`](data/); the script is [`scripts/bench/failover.py`](../../scripts/bench/failover.py).

**Summary.** Twelve runs at concurrency four all succeeded in 8.5 s, 85 runs a minute. When a
graphics-card worker died mid-run, another graphics card finished the same run 52 s later, in
both cases we saw. When the processor worker won the takeover, the run did **not** finish
(about 164 s, then failed) in both cases we saw. The series was stopped at 4 of 10 attempts on
purpose, so **no claim of ten successful takeovers is made**.

## Method

- **Target.** The public stack at `https://homelab.tail2580a5.ts.net` (Tailscale Funnel to the
  homelab). The API, PostgreSQL queue and the Homelab CPU worker run in containers there.
- **Machines (public worker names).**

  | Name | Hardware | How it runs | Claim delay |
  |------|----------|-------------|-------------|
  | Homelab CPU | the homelab's processor, single-threaded reference engine | container | 3 s |
  | Homelab GTX 1660 | NVIDIA GeForce GTX 1660, driver 595.99.02, Linux 6.8 | systemd user unit `wildfirebg-worker.service` | 0 |
  | Laptop RTX 5050 | NVIDIA GeForce RTX 5050 Laptop GPU, driver 621.24, Windows 11 | `scripts/dev/remote_worker.ps1` | 0 |

  Engine 0.2.0 (`GET /v1/health`). Queue rules (ADR-0019): lease 45 s, renewed every 15 s while
  the engine runs, three attempts at most, engine timeout 120 s.
- **Load test.** `failover.py load`: 12 runs, 4 at a time, Kresna Gorge, 500 members, 400 steps
  (the app's standard run). One run object per submission is polled every 0.25 s; compute time
  comes from the engine manifest (`runtime_ms`).
- **Takeover test.** `failover.py takeover`: submit one run of the **largest allowed size**
  (Kresna, 2000 members, 1000 steps; about 8 s of compute on the laptop GPU), poll until a
  worker that has a stop command has claimed it, stop that worker (about 1 s after the claim,
  so mid-run), then poll the same run id until it reaches a final state. `takeover_s` is the
  time from the stop command returning until then. The worker is started again afterwards and
  the script waits until `GET /v1/workers` shows it online before the next attempt.
- **Stop and start commands** (passed with `--victim "NAME::STOP::START"`, no secrets in the
  script):

  ```
  Laptop RTX 5050:    powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File <worker checkout>\scripts\dev\remote_worker.ps1 stop|start
  Homelab GTX 1660:   ssh -o BatchMode=yes velislav@homelab 'systemctl --user stop|start wildfirebg-worker.service'
  ```

- **Whoever claims is stopped.** The claim is a race between the workers that are free. The
  script stops whichever stop-able worker claimed the run, so the two victims did not alternate
  strictly: the laptop was stopped three times, the GTX 1660 once.
- **Limits of the measurement.** Times are taken on the client with a 0.25 s poll through the
  Funnel, so each is good to about half a second. The API allows 30 submissions per client per
  hour, which is why the series is short. Two calibration runs, 12 load runs and 4 takeover
  runs were submitted.

## Load results

12 runs, concurrency 4, Kresna, 500 members, 400 steps, 2 December 2026.

| | Runs | Median queue wait | Median compute | Median total | Slowest total |
|---|---|---|---|---|---|
| All | 12 | 0.86 s | 0.61 s | 1.87 s | 2.67 s |
| Homelab GTX 1660 | 8 | 0.79 s | 0.61 s | 1.61 s | 2.67 s |
| Laptop RTX 5050 | 4 | 0.99 s | 1.36 s | 2.46 s | 2.66 s |
| Homelab CPU | 0 | | | | |

Wall time for all 12: 8.5 s, so **85 runs a minute**. No run failed and no `429` came back.
The processor worker took none: it waits 3 s before it claims, and the graphics cards always
cleared the queue first. That is the designed behaviour ("GPU first"). The laptop was slower
than the GTX 1660 here (1.36 s against 0.61 s of compute); we did not investigate why. Both are far
from the CPU, which needs about 8.5 s for a 500-member run (`docs/demo.md`). One run of the largest
size (2000 members, 1000 steps) took 7.9 s of compute on the laptop.

## Takeover results

Request: Kresna, 2000 members, 1000 steps. Stop issued about 1 s after the claim.

| # | Worker stopped | Took over | Stop to final state | Outcome | Stopped worker back online |
|---|---|---|---|---|---|
| 1 | Laptop RTX 5050 | Homelab CPU | 164.9 s | **failed** | 6.2 s |
| 2 | Homelab GTX 1660 | Laptop RTX 5050 | 52.5 s | ok | 6.1 s |
| 3 | Laptop RTX 5050 | Homelab CPU | 164.0 s | **failed** | 6.8 s |
| 4 | Laptop RTX 5050 | Homelab GTX 1660 | 52.1 s | ok | 6.4 s |

Successful takeovers (n = 2): min 52.1 s, median 52.3 s, max 52.5 s. Failed (n = 2): 164.0 and
164.9 s. Raw rows: [`data/failover-takeover.csv`](data/failover-takeover.csv) and `.json`
(rebuilt from the script's progress lines; the script was stopped before it wrote its own file).

**Stopped at 4 of 10 on purpose.** The request limit of 30 an hour is shared and the pattern was
consistent, so the manager stopped the series. Two of four attempts failed. Nothing here shows
ten successful takeovers, and the live demo must not claim it.

### Why a takeover cannot be faster than about 30 to 45 s

A worker that dies stops renewing its lease. The lease is 45 s and renewed every 15 s, so it
expires 30 to 45 s after the last renewal. Only then does any idle worker's loop (every second)
return the run to the queue and a worker claim it. The successful takeovers took 52 s: about
44 s for the lease, about 8 s for the second computation of the whole run. A takeover starts
the run over from step one; the first worker's progress is lost.

### What happened in the failures (finding)

In attempts 1 and 3 the Homelab CPU claimed the requeued run. The 3 s claim delay that keeps
the processor behind the graphics cards compares the **run's age** with the delay. A requeued
run was created 45 s or more ago, so the delay is already over and the CPU wins the race with
the free GPU, about one time in two. The processor needs roughly 100 s or more for 2000 members
and 1000 steps. The final state arrived about 164 s after the stop, which is about 44 s of lease
plus the 120 s engine timeout. Hypothesis: the run hit the engine timeout and ended `failed`
(`engine_error`); we did not read the error code of those runs, so this is not confirmed.

Whichever the cause, a takeover by the processor can fail or take minutes. The queue worked as
designed; the rule for who takes a requeued run was not designed for a long run.

**Proposed fix, for the manager to decide (not in `api/` here).** Either
(a) change the claim rule so that the CPU worker also waits when a GPU worker is online, for
requeued runs (for example, measure the delay from the last requeue, not from `created_at`), or
(b) keep the rule and show failover only with a request small enough for the CPU to finish in
well under 120 s. Option (a) fixes the cause; option (b) only hides it.

### Was the result identical?

The same run id finished (`succeeded`) in attempts 2 and 4, and the run was served from the same
URLs. We did **not** compare the raster with an undisturbed run: production picks the seed on the
server and a client cannot repeat it, and the engine promises CPU and CUDA results equal within a
tolerance, not bit for bit ([benchmarks](../model/benchmarks.md)). The script stores a SHA-256
of `burn_probability.tif` for every run it completes, but the rows above were rebuilt from the
progress lines and do not include it.

## What the numbers mean (plain language)

- Many runs at once are no problem: twelve simulations of the standard size finished in under
  nine seconds in total, mostly on the two graphics cards.
- The processor is a safety net, not a worker for ordinary load. It starts only if the
  graphics cards are away.
- If a graphics-card worker is switched off in the middle of a run, the run is not lost: another
  worker picks it up and finishes it. It takes about a minute (lease 45 s, then the run is
  computed again).
- If the slow processor picks it up, a large run can take minutes or fail. That is a known
  weakness and is not shown live.

## Demo script

**Status: not yet safe to show live.** The only request size measured is 2000 members and 1000
steps. At that size, 2 of 4 takeovers succeeded (52 s) and 2 failed (about 164 s) because the
Homelab CPU took the requeued run. A request of 1000 members was **not measured**. No setup has
been measured 10 of 10, so nothing below promises a result.

Show failover live only when a GPU worker is guaranteed to take over. That means either the claim
rule has been fixed (proposal above), or the Homelab CPU worker is stopped for the demo while both
GPU workers stay online. Neither configuration has been measured 10 of 10. Rehearse it first, and
count it as safe only after a series of your own with no failure.

With that precondition met, the steps are:

1. **Show the cluster page** (`/cluster`): the machines that should run are online. Say what each is.
2. **Start a run of the measured size (2000 members, 1000 steps, about 8 s on a GPU) and stop the
   worker that claims it.** A standard 500 by 400 run takes under a second on a GPU, so only a
   large run leaves time to stop the machine. Stop it with the command above (about 1 s). The page
   shows it offline within about a minute.
3. **Wait.** In the two successful measurements the same run finished on another GPU 52 s after
   the stop. Say that the lease takes 45 s by design (it avoids declaring a slow worker dead), and
   start the stopped worker again afterwards. A run that ends on the CPU is not a demo; stop and
   explain.

## Do not show live if

- The cluster page does not show every machine you expect online, or a GPU worker's heartbeat is
  older than 15 s.
- You cannot control which worker takes over. Today the Homelab CPU takes a requeued run about
  half the time, and then a large run fails or takes over two minutes (2 of 4 attempts). Switch the
  Homelab CPU worker off only if you accept losing the safety net, or ask the manager for fix (a)
  above first.
- The audience cannot wait a minute. A takeover is never faster than about 30 to 45 s.
- A GPU job is running on the laptop's CI runner, or the jury is using the site (each takeover run
  uses submission quota that is shared by clients behind the Funnel, 30 an hour).
- You have run more than a handful of submissions in the last hour (quota; at the limit the API
  answers `429` with `Retry-After: 3600`).
- The stopped worker did not come back online in the last attempt. Restore it before anything else.

## Reproduce

```
python scripts/bench/failover.py --members 500 --steps 400 --out docs/benchmarks/data/failover-load load --runs 12 --concurrency 4
python scripts/bench/failover.py --members 2000 --steps 1000 --out out takeover --repeat 4 \
  --victim "Laptop RTX 5050::<stop command>::<start command>" \
  --victim "Homelab GTX 1660::<stop command>::<start command>"
```

The script runs each stopped worker's start command in a `finally` block (also after Ctrl-C) and
retries a failing start three times. It does not trust any value from before the stop and compares
no clocks: after a start that exits 0 it waits 10 s (longer than the API's 5 s cache), then reads
`GET /v1/workers` once every 5.5 s. The first online reading of the worker is `first`; the worker
counts as restored only when a later reading shows a different `last_seen_at` (a stopped worker's
value never changes). It gives up at `--restore-timeout` (90 s). It prints the manual start commands
first, so Ctrl-C during the restart still leaves them on the screen, and a worker that stays down is
reported on stderr with the command to start it by hand (exit code 3). An attempt is skipped
("skipped: victim not online") if a victim is not online beforehand, so nothing is stopped then. Any
`429` with a `Retry-After` above 10 s, on a POST or a GET, stops all submissions at once (exit code 2);
a shorter one is waited out by all threads together. While a long one is active, only the restore
polling goes on, at one GET every 10 s. Unit tests: `python -m unittest discover -s scripts/bench`.
