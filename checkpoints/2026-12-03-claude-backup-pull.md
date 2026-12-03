# Checkpoint: 2026-12-03, claude, laptop backup pull

- **Agent:** claude
- **Branch(es):** `feat/T-093-backup-pull`
- **PR(s):** opened this session

## Done this session

- `scripts/dev/backup_pull.ps1`: `pull` (default), `install-task`, `remove-task`; parameters `-Remote`, `-RemoteDir`, `-Destination`, `-Keep`; log `pull.log`.
- Real check: pulled 3 dumps from the homelab into a temp folder; second run copied 0 new.
- The hand-installed task was not touched. Its action still points at the old script in `WildfireBG-backups`; re-run `install-task` to switch it.
- Test `scripts/dev/test_backup_pull.py` (script text); runbook and Q&A question 29 updated.

## Decisions made or changed

- none

## Contracts touched

- none

## Blockers and open questions

- The copy exists only while the laptop is on.
