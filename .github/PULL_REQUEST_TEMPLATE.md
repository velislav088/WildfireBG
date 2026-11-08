## Title

Use a Conventional Commit subject, for example `feat(sim): add seeded ensemble runner`.
This title becomes the squash commit message and feeds the release notes.

## Linked work

- Linear issue: WIL-___ (and GitHub issue #, if one exists)
- Task brief: `agents/tasks/active/T-___.md`
- ADR (if this changes a decision or contract): `docs/decisions/ADR-____.md` or N/A

## What changed

<!-- One paragraph. What and why, not a list of files. -->

## How it was tested

- [ ] Unit tests added or updated
- [ ] Determinism check (engine changes): same seed, same output
- [ ] CPU and GPU agree within tolerance (engine changes after CUDA lands)
- [ ] Contract tests pass (`docs/api.md`, `docs/engine-interface.md`), if touched
- [ ] Manual check (UI changes): screenshot attached below

## Checklist

- [ ] CI is green
- [ ] Every new source file has the SPDX header `GPL-3.0-or-later`
- [ ] User-facing strings go through i18n, with English as the source
- [ ] Docs updated (`docs/`, module README), or N/A
- [ ] Checkpoint added to `checkpoints/` for this session
- [ ] No secrets, no large data files, no `Co-Authored-By` or AI attribution in commits or this text

## Screenshots (UI changes)

<!-- Attach here. -->
