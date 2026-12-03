# Checkpoint: 2026-12-02, claude, deploy, GPU workers and web items

- **Agent:** claude
- **Session length:** about 9 hours (the whole day's session, as manager under the delegation until 4 December)
- **Sprint:** 2
- **Branch(es):** `docs/checkpoint-2026-12-02-deploy-and-gpu-workers` (this file); earlier branches of the day are merged
- **PR(s):** #169-#177, #143, #135, #179, #180, #181, #182, #183 merged

## Done this session

- Merged nine Dependabot PRs (#169-#177), the cluster API (#143), the smoke script and uptime workflow (#135), the cluster page (#179), public worker names (#180), millisecond run times (#181), run time, device and history (#182) and the wind compass with current wind (#183). Each had green checks and an independent Codex review (documentation excepted).
- Public site live over a Tailscale Funnel at https://homelab.tail2580a5.ts.net (Caddy on 127.0.0.1:8181 behind it). The homelab runs the Compose stack at main `b679022`.
- Both GPU workers run on the deployed stack: the homelab GTX 1660 (systemd user unit, Linger on) and the laptop RTX 5050 (`scripts/dev/remote_worker.ps1 start`), both through a limited `wildfire_worker` login to PostgreSQL published on the tailnet address only. Public `/v1/workers` lists three machines with CUDA device names on real runs.
- Measured on the real stack: after stopping the laptop worker the public API showed it offline after 41 s.
- Linear comments written on WIL-49, WIL-85, WIL-39, WIL-112, WIL-69 and WIL-67.

## Decisions made or changed

- none (no ADR). Under the maintainer's manager role: the first-screen JavaScript budget went from 120 to 122 KiB (cluster route) and then to 125 KiB (history and wind work), the second on his explicit approval on 2 December. The limit counts lazily imported chunks that load before any result exists (`FIRST_SCREEN_LAZY` in `web/scripts/check-budget.mjs`).
- The maintainer's model table of 2 December is in memory (plan: Opus high; build: Sonnet medium; UI: Opus medium; security audit: Opus xhigh; code review: the Codex CLI).

## Contracts touched

- `docs/engine-interface.md`: none
- `docs/api.md`: none (the run's optional `device` and `worker` were already documented)
- `config/spread_model.yaml`: none

## Tests and checks

- Web at main: Vitest 202 passed, Playwright 108 passed on a private port (two `sheet.e2e.ts` tests hard-code port 4173 and fail only there).
- Map first screen 124.5 of 125 KiB gzip.
- `scripts/smoke.py` passes against the public URL after each deploy.

## Blockers and open questions

- Accepted risks: nftables rules are not applied (needs sudo); after a reboot Docker may start before the tailnet address exists, so the postgres container can fail until `bash deploy/compose.sh up -d` is run (fix is a systemd drop-in, needs sudo).
- Not tested: reboot of the homelab, power cut, hotspot for the laptop worker (M-26 and T-087); the laptop worker does not start at logon (WIL-95).
- WIL-69: "a run opened later from its address" cannot be met, the app has no address for a single run.
- `PUBLIC_BASE_URL` repository variable (uptime watch) is the maintainer's to set.

## Proposals outside scope

- Settlements (WIL-107) and Bulgaria-wide tiles (WIL-108) stay in review; see their issues.

## Next three actions

1. [claude] [WIL-111 T-077] Review and merge the security hardening, then apply the Caddy changes on the homelab.
2. [claude] [WIL-70 T-038] Review the failover measurements, then decide what is safe to show live.
3. [maintainer] [WIL-135 M-26] A restart test and a hotspot test with an agent.
