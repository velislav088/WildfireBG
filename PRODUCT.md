# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

Primary: the general public, who want to understand how wind and terrain shape where a wildfire spreads in Bulgaria. They are not assumed to be professionals. They arrive at the map to explore a "what if" (click a point, set the wind) and leave with a clearer sense of the pattern.

Secondary, documented in the repository: fire planners and trainees, who use it as an educational decision-support aid, and the national informatics tournament jury, who judge explanation, depth, a working demo, and visible effort. Future work should not design for the secondary audiences at the expense of the public one, but must not break their needs either (the model must stay inspectable).

## Product Purpose

WildfireBG is a browser map tool for Bulgaria. A user clicks an ignition point, sets wind speed and direction, and receives a burn-probability overlay computed from thousands of randomized spread simulations on a GPU (CPU reference engine first).

It exists as an educational prototype: to make the spread model transparent and to show how wind and terrain shape fire behaviour. Success means a visitor can run a simulation end to end in the browser, understand what the overlay means, and see that it is an estimate, not a forecast. The project is a national informatics tournament entry with a 4 December 2026 deadline and a feature freeze on 1 December 2026.

## Positioning

A transparent, documented spread model with an engine the visitor can inspect, run in the browser against a real Bulgarian map. Operational wildfire tools hide their models behind a forecast; WildfireBG shows its model and labels every output as an unvalidated educational estimate.

## Operating Context

- The visitor uses a desktop or phone browser with a map. Internet access is needed for base tiles; markers and probability layers render locally.
- Runs are asynchronous: a job is queued, runs, then succeeds or fails. The UI shows that progress honestly.
- The interface is bilingual (English and Bulgarian) through an i18n layer. Map attribution and tile labels keep their source language.
- Input data comes from Copernicus (DEM, land cover) and Open-Meteo (weather). Attribution lives in `docs/data/ATTRIBUTION.md`.
- The GPU worker runs on the maintainer's laptop during development.

## Capabilities and Constraints

Confirmed capabilities:
- Click-to-ignite on a map of Bulgaria, wind speed and direction controls.
- Run queue with status polling; results rendered as a coloured probability overlay.
- A synthetic landscape and the real Kresna Gorge tile.
- English and Bulgarian UI, and a Ctrl+K command menu.
- Planned before the freeze: home page (T-058), fire growth over time with a slider and a growth chart (T-053), reorganised command menu (T-059).

Constraints:
- No accounts or user logins in the MVP.
- No live weather, historical wind, spotting, crown fire, Rothermel or FARSITE integration, per-cell moisture, or other regions. These are named as future work, not promised features.
- No language model runs inside the simulation. The product must not present itself as an AI product.
- Every output is an unvalidated educational estimate. Copy and design must not imply operational accuracy.

Terminology: "burn probability" and "spread simulation". Avoid "forecast", "prediction", and "alert" for simulation output.

Undecided: whether simulation steps may be shown as approximate minutes (T-060).

## Brand Commitments

- Name: "WildfireBG" is the working name and is NOT confirmed (decision M-22). Keep the product name in one place in code, and write no domain name into the repository.
- Design language (maintainer's decision, 12 November 2026, recorded in T-057): Apple's Human Interface Guidelines applied to the web, with Apple Maps on the web as the reference product, Radix Colors as the colour system, tokens only. No Apple fonts, icons, logos or screenshots.
- Voice: plain and honest about limits; explanatory rather than alarmist.
- Licensing: GPL-3.0-or-later code; SPDX header on every source file.

## Evidence on Hand

All numbers come from `docs/report/report.md` on `origin/main`; copy them from there, never restate them from memory.

- A real Bulgarian tile (Kresna Gorge, 512 × 512 cells of 30 m) runs in the web app.
- CUDA matches the CPU reference exactly on 15 runs, on an RTX 5050 Laptop GPU and a GTX 1660.
- Measured speed-up: about 10 to 13× CUDA over a single-thread CPU (report, speed section).
- The Kresna 2017 comparison was done and is a poor match. Present it the way the report does, as honest evidence of limits.
- Real screenshots and report figures: `docs/demo/screenshots/`, `docs/report/figures/`.
- No logo, no testimonials, customers or usage numbers. Do not invent any.

## Product Principles

- Show the model, do not hide it: the visitor should be able to see what drives the result.
- Label estimates as estimates: honesty about limits is part of the product, not a footnote.
- Explain before impressing: the overlay must be understandable to someone with no fire background.
- Make the wait legible: queued, running, and failed states are shown plainly.
- Keep both languages first-class: Bulgarian is not a translation afterthought.

## Accessibility & Inclusion

- Full English and Bulgarian interface text through the i18n layer.
- The probability overlay must not rely on colour alone to convey its meaning. (Requirement stated here as a product-level commitment for the design pass to satisfy.)
