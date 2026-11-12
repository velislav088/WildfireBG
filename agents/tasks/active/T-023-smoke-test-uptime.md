# T-023: Public URL smoke test and uptime watch

- **Status:** Local smoke runner implemented and verified; draft PR for review. Public/tethered/scheduled acceptance waits for T-014 and PUBLIC_BASE_URL
- **Owner:** agent:codex
- **Sprint:** 1
- **Depends on:** T-014
- **Linear issue:** WIL-48
- **Related ADRs:** ADR-0018
- **Branch:** `feat/T-023-smoke-test-uptime`

**Host change, 12 November 2026 (ADR-0022).** The public site runs on the homelab behind a
Cloudflare Tunnel, not on a VM. Where this brief says "the VM", read "the homelab".
The uptime watch now also decides something: on 24 November its record is read to choose between
the home server and a VM (ADR-0022, section 6). Keep the result of every run (GitHub keeps the
workflow runs; say in the runbook how to list the failures). In "The site is down", add two
causes to check first: the home server or its internet is off, and another container on that
machine has filled the disk or the memory. The certificate is Cloudflare's, not Caddy's.

## Goal

Know within minutes if the public demo is down, and have a scripted check that proves it works
end to end.

## Scope

**In scope**

- `scripts/smoke.py` (Python 3.12, standard library only) and its unit test.
- `.github/workflows/uptime.yml`.
- `docs/runbook.md`: "The site is down".

**Out of scope**

- Any `api/` or `deploy/` change. Third-party monitoring services.

## Acceptance criteria

- [x] `python scripts/smoke.py <base-url>` checks, in order: `GET /v1/health` is 200; `GET /v1/landscapes` lists `synthetic-01` and `kresna`; one small run on `synthetic-01` (ensemble 50, 100 steps, the burnable point from `docs/demo/README.md`, a fresh `Idempotency-Key`) reaches `succeeded` within 120 s; `burn_probability.tif` downloads, is larger than 1 kB and starts with a TIFF signature; the web page at `/` returns 200 and contains the application root element. It prints one line per step and exits non-zero on the first failure.
- [x] It never prints or stores a secret, and it has an SPDX header and a unit test for its failure paths against a local fake server.
- [ ] `.github/workflows/uptime.yml` runs the script every 30 minutes and on manual dispatch, reading the address from the repository variable `PUBLIC_BASE_URL`. With the variable unset the job skips with a clear message. A failed run notifies the maintainer through GitHub's failure e-mail; the runbook says how to check that the notification setting is on.
- [x] The workflow file states the removal date (after 4 December 2026), and a Backlog issue exists to remove it.
- [x] The runbook's "The site is down" section gives the order of checks: DNS, certificate, `docker compose ps`, logs, disk, database, workers, and the local-stack fallback.
- [ ] The script passed once from a phone network (tethered laptop), not only from the VM or CI. Recorded in the checkpoint.
- [x] Each smoke run counts against the rate limit of its client address (30 per hour); at two runs per hour from CI this is safe. Stated in the script's header comment.

## How to test

```
python scripts/smoke.py http://127.0.0.1:8000        # against the local stack (scripts/dev/demo.ps1 start)
python -m unittest scripts/test_smoke.py              # failure paths against a fake server
python scripts/smoke.py https://<domain>              # after T-014
```

A TIFF file starts with the bytes `II*\0` (little-endian) or `MM\0*` (big-endian).

## Notes for the agent

- The local stack serves the API on one port and the web app on another. Give the script an
  optional `--web-url` for that case; in production both are the same origin.
- The scheduled workflow runs on GitHub-hosted runners. It must not use the self-hosted GPU
  runner and needs no secret.
- A new workflow file runs only from the default branch. Test the job with manual dispatch after
  the merge, and record the run in the checkpoint.
- The repository variable is set by the maintainer (Settings, Secrets and variables, Actions,
  Variables). Ask for it in a comment on the Linear issue once the site is live.
- GitHub sends the failure e-mail for a scheduled workflow to the user who last changed the
  schedule. Commits are authored under the maintainer's account, so that is the maintainer.

## Done when

Definition of done holds, the criteria above are met, and one green scheduled run is linked in
the checkpoint.

## Local-first evidence, 13 November 2026

Fake-server success/failure suite passes, including ten failure modes and fresh idempotency
keys. Real isolated Compose smoke passed at `run_05f7b445295440208ba04715f0271eb1`.
Removal Backlog issue: WIL-102 (after 4 December). No public URL configured, phone-network
check, notification delivery or scheduled green run is claimed. See the session checkpoint.
