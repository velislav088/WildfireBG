---
version: 1
slug: "web-index-html"
primary_target: "web/index.html"
related_targets: ["web/src/App.tsx"]
---

# Surface brief: home page (/) and map tool (/map)

Confirmed by the maintainer on 14 November 2026 through `/impeccable shape`.

## Scope and modes
- `/` home page: Persuade. A member of the public or a jury member understands the project in under a minute and reaches the map in one click.
- `/map` map tool: Operate. Choose a point, set the wind, run, read the overlay, watch growth over time.
- Build order: T-057 (design system and restyle), T-058 (home page), T-053 (growth over time), T-059 (command menu), then a new first-run task.

## Outcome
The visitor understands, in this order: (1) wind and terrain shape the spread, so they change the wind and run again; (2) burn probability is the share of simulated fires that reached a cell, not a forecast.

## Direction (pinned, no roll)
Maintainer's decision of 12 November 2026 (T-057): Apple Human Interface Guidelines on the web, Apple Maps on the web as the reference product, Radix Colors with fixed step roles, tokens only. Map fills the window, controls float in translucent panels, bottom sheet on phones. Ember only for ignition and a run in progress; viridis only for data. System font stack or one self-hosted face with full Cyrillic. Implemented by T-057 (PR #131, `web/DESIGN.md` version 3), which replaces the "field sheet" world of version 2.
Focal moments: on `/map`, the growth-over-time slider (T-053); on `/`, the real Kresna overlay beside "Open the map".
seed: none (pinned): "Apple's Human Interface Guidelines, applied to the web. The reference product is Apple Maps on the web: the map fills the window, controls float over it in translucent panels, and the phone uses a bottom sheet."

## Proof
Only material in `docs/report/report.md`: a real Kresna result image, the measured CUDA speed-up on the two tested cards, the exact CPU/CUDA match, and the Kresna 2017 comparison stated as a poor match.

## States
First visit with nothing selected; point chosen; queued; running; succeeded; failed; expired; ignition outside the landscape. Both themes and both languages, 360 px to desktop. The disclaimer is visible without scrolling at 360 x 780.

## First run (new task, after T-053)
In-place guide on the map: the three numbered steps are highlighted in turn until the first successful run, then never shown again (kept per browser in try/catch storage). No modal tour.

## Anti-goals
Anything that reads as an official forecast or an alert; alarmist tone; Apple's fonts, icons or screenshots; invented claims.

## Open decisions
- Product name (M-22, latest useful date 19 November). Keep it in one place in code.
- Whether steps are shown as approximate minutes (T-060).
