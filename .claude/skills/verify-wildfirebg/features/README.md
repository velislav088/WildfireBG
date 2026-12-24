# WildfireBG verification map

This folder is the maintained source for verifying what a WildfireBG user can do in the web
app. Read this index before you drive the app, then use the matching feature file as the
recipe. Launch, doctor, evidence and cleanup are in [`../SKILL.md`](../SKILL.md).

## Baseline preconditions

- This checkout's native demo is running (`scripts/dev/demo.ps1 start`) and
  `node .claude/skills/verify-wildfirebg/scripts/doctor.mjs` exits 0.
- The web and API URLs come from `runs/local-demo/state.json`. Never use another
  checkout's instance or the hosted site.
- The only landscape is `synthetic-01` (512 × 512 cells of 30 m, 6 s per step under model 0.4), unless
  the Kresna tile was built into `data/landscapes/`.
- The browser has internet access for OpenStreetMap tiles. Simulations work without it.

## Driving conventions

- The harness is Playwright from `web/node_modules`, loaded with
  `createRequire(<repo>/web/package.json)`. `scripts/drive-run.mjs` is the template.
- Take every visible label from `web/src/i18n/locales/<en|bg>/*.json`, never from memory.
  Prove a feature in both `en` and `bg` when the change touches text.
- Prefer roles and accessible names. The only class handles are `.probability-image` and
  `.landscape-extent`.
- Read run ids from the `POST /v1/runs` response.
- A new browser context starts with no run history and the browser's own language.

## Proof and skip reporting

- Capture the user action and the resulting state: screenshots before and after, plus the
  `/v1` requests with their status codes.
- Confirm a run from a second view: `GET /v1/runs/{id}` and its stored
  `burn_probability.tif`.
- Record the feature id and the entry point used with every artifact. Write the evidence to
  `runs/verify-evidence/<timestamp>-<feature>/`.
- When a precondition is missing (no Kresna tile, no named worker), report the journey as
  failed and give the reason. Do not report it as verified through another path.

## Feature entry contract

Each feature file starts with an H1 title and one paragraph on the user-visible behaviour.
It then has exactly four H2 sections, in this order: `Sub-features`,
`How to get to it (user POV)`, `Driving it with Playwright` (starting with
`Preconditions:`) and `Gotchas`.

## Features

- [Run a simulation](./run-simulation.md): ignition, wind, simulated time, run, overlay,
  legend, opacity and time slider. **Proven by `scripts/drive-run.mjs`.**
- [Run history](./run-history.md): the result line and the list of recent runs in this
  browser session.
- [Language](./language.md): switching English and Bulgarian without losing the result.
- [Cluster page](./cluster.md): machines, totals and the waiting queue, refreshed live.
- [Reading pages](./reading-pages.md): home, guide, how it works, method, Kresna, and
  navigation between them. **Home, how it works, method and Kresna are proven by
  `scripts/drive-pages.mjs`.**
