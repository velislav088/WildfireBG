# Checkpoint: 2026-11-12, claude, planning (second session of the day)

- **Agent:** claude (planning, with the manager role the maintainer delegated on 12 November)
- **Session length:** the evening part of the planning session of 12 November
- **Sprint:** 0 ends, 1 begins
- **Branch(es):** `docs/planning-2026-11-12-homelab-host-and-ui`
- **PR(s):** the pull request that carries this file. Merged earlier in this session: #125
  (planning), #126 (presentation), #128 (GTX 1660 result). Open: #127 (T-045), waiting for Codex.

## What the maintainer said

After the first planning session he tested the demo site and answered the open questions:

1. The domain is `wildfirebg.app`.
2. No VM for now. The site runs on the home server (the homelab), where Tailscale and Docker
   Engine are already set up. A firewall should be set up there.
3. The laptop runner is started.
4. Agents may merge on green checks and a review from the other agent until 4 December.
5. Can the whole project be started with one command? If so, it must be in the README.
6. From his test of the demo: there should be a home page; the result should show a timestamp of
   the simulation; the interface needs more work, with the `frontend-design` skill, on a real
   design system and colour system (Apple as the model); the Ctrl+K menu is unorganised.
7. Remake the plan to include these.

## Done this session

- **Merging rule** written into `agents/README.md` ("Merging until 4 December"), `CLAUDE.md`,
  `AGENTS.md`, both prompts and `CONTRIBUTING.md` (in #125). Then merged #125, #126 and #128 under
  it: documentation only, every check green.
- **Homelab inspected** over SSH, read-only, without `sudo`: Docker 29.8.0 and Compose v5.5.1,
  the user is in the `docker` group, `ufw` is active and enabled, about ten unrelated containers
  publish ports on every interface, 9 GB of memory and 179 GB of disk are free, uptime 6.5 hours.
- **ADR-0022** records the host decision and how the public reaches the homelab.
- **README quick start** replaced the placeholder: the one command, and the one-time setup.
- **Four interface tasks** planned with briefs: T-057, T-058, T-059 (new) and T-037 (was
  optional, now required, with the timestamp).
- **`docs/plan.md` remade:** scope, sprint goals, the execution diagram with three paths, the
  milestone table, the machines (no VM), the risk register, the decisions and the maintainer's
  list.
- **Briefs brought in line:** T-014 (host change, tunnel, no published ports, one command from a
  fresh clone), T-023, T-024 and T-047 (the host is the homelab). T-042 moved to `done/`.
- **Linear:** M-20 rewritten for the domain, Cloudflare and the tunnel, with a comment that
  records his decisions and what was found on the homelab; T-057, T-058 and T-059 created; T-037
  promoted and extended; the chain T-057, T-058, T-059, T-037, T-053 set with "Blocked by"; M-07
  and M-19 closed with a comment; T-026 put back to In Review after the merge closed it.

## Decisions made or changed

Each was made under the delegation of 12 November and is on its Linear issue.

1. **The public reaches the homelab through a Cloudflare Tunnel** (ADR-0022, section 3). The
   maintainer decided the host; this is the way in. Reasons: no router port is opened, the home
   address is not published, it works behind provider address translation, and it gives the HTTPS
   that `.app` forces. Cost to him: a free Cloudflare account and moving the domain's nameservers.
   He can reverse it in a comment on M-20; the alternative is ports 80 and 443 on the router.
2. **No firewall change.** `ufw` is already active on the homelab. The stack is designed to
   publish no port, so it needs no rule. Docker publishes ports past `ufw`, so `ufw` does not
   cover the containers that are already there; that is the maintainer's to look at, and the
   comment on M-20 says so. No `sudo` was used on the homelab.
3. **The host is reviewed on 24 November** with the uptime record from T-023 (ADR-0022,
   section 6). A VM takes the same files.
4. **Design system:** Apple's Human Interface Guidelines as the design language, with Apple Maps
   on the web as the reference product, and Radix Colors as the colour system. Reasons: he named
   Apple; the guidelines are a complete, public language for exactly this kind of app; Radix
   Colors gives scales with a fixed role per step and matched dark values, as plain CSS variables,
   so the JavaScript budget is untouched. Apple's fonts and icons are not used (licence).
5. **"Timestamp of the simulation" is read as the date and time a run was computed.** It goes
   into T-037 with the device and the duration. Simulated time is the animation (T-053), and it
   stays in steps: a step has no calibrated duration. If he meant fire time in hours, that needs a
   model decision first. Asked.
6. **The web tasks are one chain,** T-057, T-058, T-059, T-037, T-053, because they edit the same
   files. If T-037 is not merged by 22 November, T-053 starts without it.
7. **Claude Code works on two paths at once,** `api/` and `web/`, as two sessions. They share no
   file.
8. **The one-command start from a fresh clone is part of T-014,** not a new task: the Compose
   files that deploy the site also start it on localhost.
9. **Documentation-only pull requests merge on green checks alone.** This was in the question
   the maintainer answered with yes.

## Contracts touched

- `docs/engine-interface.md`: none
- `docs/api.md`: none
- `config/spread_model.yaml`: none
- ADR-0018: its status line now points at ADR-0022. Its body is unchanged.

## Tests and checks

- #125, #126 and #128: every check green before the merge; CI on `main` after them is recorded in
  the pull request that carries this file.
- `bash scripts/check_commits.sh origin/main HEAD`, `bash scripts/check_spdx.sh`,
  `git diff --check`: clean.
- The README commands were compared line by line with `docs/runbook.md` ("Run the demo locally").
  They were not run again in this session; the local stack was last run on 12 November for T-045.

## Blockers and open questions

- **M-20** (domain, Cloudflare, tunnel) is the only thing the deployment path waits for.
- **For the maintainer:** is the timestamp in decision 5 what you meant? Is Cloudflare acceptable,
  or do you prefer router ports? May agents use `sudo` on the homelab (for the reboot test and the
  systemd unit of T-047), or do you run those steps?
- #127 (T-045) waits for Codex's review. T-046 builds on it.

## Proposals outside scope

- `docs/deploy-handoff.md`, `docs/architecture.md` and `docs/runbook.md` still describe the VM.
  They are Codex's files and are named in the T-014 brief.
- The report (English section 8, Bulgarian equivalents) says where the site is hosted only in
  general terms; check it at the fact pass (T-015) once the site is live.
- The unrelated containers on the homelab publish ports on every interface. Whether any is
  reachable from the internet depends on the router. Not this project's to change.

## Next three actions

1. [claude, API path] [WIL-84 T-046] Queue rules for remote workers, on top of T-045.
2. [claude, web path] [WIL-97 T-057] Design system; start with the `frontend-design` skill.
3. [codex] Review #127, then [WIL-39 T-014] the deployment files against ADR-0022.

## Notes for the next session

- The worktree of this session, `WildfireBG-sprint-1112`, still holds a CUDA build of `main` in
  `sim/build-cuda`. Remove the worktree after this pull request is merged.
- On the homelab, do not publish host ports and do not touch the other containers. `ss -tln` and
  `docker ps` there show what is in use. This repository is public, so the list is not written
  here.
