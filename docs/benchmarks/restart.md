# Restart and power-cut test

Measured on 3 December 2026 on the live stack (task M-26). Docker containers on the homelab
(postgres, api, caddy, cpu worker), the GTX 1660 worker as a systemd user unit, the laptop worker
and the Tailscale Funnel.

## Method

Each fault was injected on the live stack, then the recovery was observed without human action
unless stated. The smoke test is [`scripts/smoke.py`](../../scripts/smoke.py) (health, landscapes,
a run, TIFF, web). The reboot was a real reboot of the homelab by the maintainer.

## Results

| # | Test | Result |
| --- | --- | --- |
| 1 | PostgreSQL crash: all PostgreSQL processes killed with `kill -9` during a running 2000x1000 run | Log: `database system was not properly shut down; automatic recovery in progress`. Ready to accept connections within 1 s. The run still finished (succeeded in about 7 s). |
| 2 | GPU worker process killed (SIGKILL) | The systemd unit (`Restart=always`) brought it back. |
| 3a | 4-minute database outage, before PR #192 | The laptop worker stayed offline: it exited with `ConnectionTimeout`. |
| 3b | 40 s PostgreSQL stop, after PR #192 (workers retry with capped backoff 1, 2, 4, 8, 15 s and never exit; laptop supervisor and a per-user logon scheduled task) | All three workers online again within about 15 s after the database returned. Laptop log: `worker_loop_failed` x5, then `worker_loop_recovered`. Smoke test passes. |
| 4 | Real reboot of the homelab, boot at 18:11:23 UTC | Containers (postgres, api, caddy, cpu worker) up and healthy in about 24 s with no human action (`restart: unless-stopped`, Docker enabled). The public site returned 200 at the first check about 25 s after boot. The GTX 1660 worker (systemd user unit, lingering) started at 18:11:37, logged `worker_loop_failed` `OperationalError` for the first seconds while PostgreSQL was still starting, then recovered by itself. Tailscale Funnel still served on `https://homelab.tail2580a5.ts.net` (target `127.0.0.1:8181`). All three workers online 10 s after the first check (the laptop worker was not rebooted and kept running). Smoke test passed (health, landscapes, a run, TIFF, web). |

Caveat: `docker kill` is treated by Docker as a manual stop, so containers do not restart after it.
A crash or a reboot does.

## Not tested

- A real power cut with a run in flight. For the stack a power cut is the same as a reboot, but
  PostgreSQL crash recovery was tested separately (test 1).
- A reboot of the laptop and its logon task. The task is installed and verified in the scheduler,
  but has not yet been exercised by a logon.
