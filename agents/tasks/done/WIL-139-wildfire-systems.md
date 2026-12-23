# WIL-139 — Compare wildfire systems for the defence

- **Status** Done (24 December 2026)
- **Owner** Maintainer-requested interactive session
- **Milestone** National olympiad, weeks 1–2
- **Depends on** None
- **Linear issue** [WIL-139](https://linear.app/wildfirebg/issue/WIL-139)
- **Related ADRs** None changed
- **Branch** `docs/WIL-139-wildfire-systems`

## Goal and scope

Give the scope review and defence a comparison in `docs/wildfire-systems.md`.
Research only. No product, contract, deployment or agency outreach changes.

## Acceptance criteria

- [x] Compare Copernicus EMS, all three EFFIS products, NASA FIRMS, the Bulgarian fire
  and forest agencies, BG-ALERT, РИОСВ, FARSITE/FlamMap, Cell2Fire and WRF-SFIRE.
- [x] Cover purpose, resolution, latency, users, spread simulation and Bulgarian coverage.
  Include regional environmental data and a contact route.
- [x] Examine practical limits, sector workflows, potential gaps and stronger alternatives.
- [x] Link each claim to evidence and label unresolved claims UNVERIFIED.

## How to test

Check each row against its sources, render the Markdown tables and check the links.
Run `git diff --cached --check` and `python scripts/ci/check_private_data.py`.

## Done when

Follow the [definition of done](../../shared/definition-of-done.md).
