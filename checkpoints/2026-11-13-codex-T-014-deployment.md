# Checkpoint: 2026-11-13, codex, T-014 deployment

- **Agent:** codex
- **Session length:** deployment implementation and integration checks
- **Sprint:** 1
- **Branch:** `feat/T-014-deployment`, rebased on `68f8886` after #127 merged
- **PR:** draft deployment PR carrying this checkpoint; do not merge before T-046.

## Done this session

- Read current repository agent files, latest planning checkpoint and Linear working
  agreement/schedule. Preserved the old main checkout's uncommitted work.
- Reviewed and merged #127; main CI green; WIL-83 Done with all acceptance items checked.
  Its separate closeout PR moves the brief to done and records both browser overlay runs.
- Implemented isolated Compose services, CPU engine/API image, real web/Caddy image,
  optional tunnel image/profile, fixed proxy addresses outside a dynamic allocation pool,
  migration/landscape initialization dependencies, health checks and restart policies.
- Added validated hosting wrapper, optional tailnet-only PostgreSQL override, pinned raster
  generation, tag-only updater and atomic compressed metadata backups retaining seven.
- Added Docker-only quick start, deployment README, operational instructions, runbook links,
  topology/handoff updates and CI image/real-stack/proxy checks. No API behavior changed.

## Tests and checks

- Homelab Docker/Compose/SSH verified without sudo. Existing containers and network subnets
  inventoried read-only. All test resources use project `wildfirebg-t014-review`; no unrelated
  container was stopped or changed. Caddy test port is loopback-only; SSH forwarded it locally.
- API, web/Caddy and optional tunnel images built successfully. API/worker/PostgreSQL/Caddy
  reached healthy; migrate and landscape initialization exited successfully.
- Synthetic and Kresna generated on Linux and both matched their committed raster checksums.
  API/worker mount them read-only. Health and SPA `/map` fallback passed.
- Real CPU runs and both downloads passed against merged T-045 code. Stamped build verified
  `engine_commit=68f8886` in `--version` and returned manifests. Example runs:
  Kresna `run_e0368888a00a406c9b0b0cbb348f700e`, synthetic
  `run_f53f1ed0cdfd4d0b8fd6ec246f6e8f6b` (5 members, 10 steps).
- Browser PR #127 acceptance: synthetic `run_7de9d20ecd204e5d8f501514d8671023`, Kresna
  `run_17671a4b9d8c48c28505dc6c2ee6b807` (500 members, 400 steps, 512x512 loaded overlays,
  zero browser errors). This is isolated stack validation, not a public-domain check.
- Untrusted `CF-Connecting-IP`/`X-Forwarded-For` rejected. A test client at the trusted tunnel
  address exhausted one address's 30-run budget; a second address still received 202.
- Actual compressed dump restored into scratch database: source/restored `runs` count 5/5,
  restored `run_outputs` count 0 as designed. No live database was overwritten.
- Offline regression suite: 11 passed on Linux; Windows 10 passed, one POSIX-only stub test
  skipped. Covers checksum mismatch, private/tunnel configuration, address pools, invalid refs,
  failed backup preservation, seven-dump retention and restore stdin preservation. Ruff clean.
- CI is configured to build all three images, start the real CPU stack and check proxy budgets.
  PR CI passed on head `8dfc431`: https://github.com/velislav088/WildfireBG/actions/runs/43323374672 . The deployment job built all images and passed the real run/proxy checks.

## Review findings and implementation rulings

- Independent review found missing per-run engine provenance (P2). Fixed by stamping the
  generated version header from the checked-out Git commit, without copying `.git` or editing
  sim source. Verified in `--version` and real manifests. The raw Docker-only demo can still
  report `unknown`; hosted builds resolve Git automatically and CI supplies its SHA.
- Fixed build-context TIFF exclusion, rasterio's missing libexpat runtime dependency, dynamic
  IP collision and wrapper stdin consumption discovered by real build/start/restore tests.
  The stdin and IP fixes have regression tests; image builds exercise the runtime dependencies.
- Other review notes fixed: shell syntax check loops over every script; private backup
  directories excluded from the Docker context.
- Existing design already approved: no new ADR or contract approval was needed. The current
  brief plus the latest Linear comments supersede the stale VM/Caddy-TLS description text.
- The engine/header stamping is build metadata only. No engine algorithm/config/model change.
- The API uses a read-only scratch mount to permit pre-T-045 testing; T-045 serves stored bytes.
  Request/log retention remains a documented operational follow-up; no deletion policy invented.

## Blockers and remaining acceptance

- WIL-84 T-046 is still Todo. Do not merge deployment until it is merged, rebase and run the
  full stack again; configured delay/lease/attempt values cannot prove unimplemented behavior.
- M-20/M-22: no tunnel credentials/domain. No public service launched, no account created.
- Real tagged update/rollback, public TLS/browser checks, maintainer reboot, and the maintainer's
  from-scratch runbook exercise remain unchecked. Agents do not use sudo on this host.
- The old T-045 worktree holds an ignored validation venv; its owner should retain/move it
  rather than deleting another session's working environment during merge cleanup.

## Next three actions

1. [claude] [WIL-84 T-046] Implement queue rules now that T-045 is Done; review deployment.
2. [codex] [WIL-48 T-023] Write/test local smoke checks while deployment/public access waits.
3. [codex] [WIL-39 T-014] Rebase after T-046, rerun Compose, exercise release rollback and
   finish the domain/reboot/operator acceptance checks with the maintainer.

## Notes for the next session

The homelab test snapshot is an archive, not a Git checkout. For test-only wrapper use its
explicit `WILDFIRE_ENGINE_COMMIT`; a real deployment must use a dedicated clean Git clone.
No host address, domain, password or token was written into repository files. The local
quickstart password is the documented loopback-only default, never a hosting credential.
