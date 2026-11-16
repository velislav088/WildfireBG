# T-058: Home page for the site

- **Status:** In Review (PR #134; QA changes required; still depends on T-057)
- **Owner:** agent:claude
- **Sprint:** 1
- **Depends on:** T-057
- **Linear issue:** WIL-98
- **Related ADRs:** ADR-0005, ADR-0020
- **Branch:** `feat/T-058-home-page`

Written on 12 November 2026 from the maintainer's review of the demo (M-07): "there should be a
home page".

## Goal

A visitor who opens the site sees first what WildfireBG is, and then the map. Today the site
opens straight into the map tool with no explanation. A jury member, or anyone who gets the link,
should understand the project in under a minute and reach the map with one click.

## Scope

**In scope**

- A home page at `/`, in English and Bulgarian, on the tokens from T-057.
- The map app at `/map`. A small router in `web/src/` (no new dependency unless it fits the
  budget).
- `web/index.html`: the static shell for the home page.
- Locale files, unit tests, Playwright flows.
- One result image for the page, taken from a real run (`docs/demo/screenshots/`).

**Out of scope**

- Accounts, a blog, analytics, cookies, a contact form.
- Any API change. Any change in `deploy/` (see the note on the Caddyfile).
- New facts. Every statement on the page is already in `docs/report/report.md`.

## Content

In this order. Each number is copied from `docs/report/report.md`; the pull request lists the
section each one comes from.

1. **What it is**, in one sentence, with one button: "Open the map".
2. **The disclaimer:** an educational model, not an official forecast.
3. **How it works**, in three steps: choose a point, set the wind, read the burn-probability
   map. With a real result image.
4. **Why a GPU:** thousands of randomized simulations at once, with the measured speed-up and the
   two cards it was tested on.
5. **How honest it is:** the comparison with the Kresna fire of 2017, stated as the report states
   it (a poor match, and why).
6. **Links:** the source code, the report, the data attribution, the licence.

## Acceptance criteria

- [ ] `/` shows the home page and `/map` shows the map app. A reload and a direct link work on both in the local stack (`scripts/dev/demo.ps1`).
- [ ] Run addresses that work today still open their run. A test covers one.
- [ ] The home page does not load Leaflet, the map tiles or the GeoTIFF decoder. Its first-screen JavaScript is within the budget of `web/DESIGN.md`; Lighthouse mobile performance is at least 90 and layout shift is 0.
- [ ] Every text is in the English and the Bulgarian locale files (`npm run check:locales` passes). The language switch and the theme choice are on the home page.
- [ ] The disclaimer is visible without scrolling at 360 by 780.
- [ ] Every number on the page is in `docs/report/report.md` with the same value. A unit test reads the numbers from one module that the page uses, so a later change is made in one place.
- [ ] Axe passes in both themes and both languages. No horizontal scroll at 360 px.
- [ ] The page uses only tokens from T-057 (`npm run check:tokens` passes).
- [ ] Unit and Playwright tests. CI is green.

## How to test

```
cd web
npm run lint && npm run typecheck && npm test -- --run
npm run check:locales && npm run check:tokens
npm run build && npm run check:budget
npx playwright test
```

Then in the browser on the local stack: open `/`, press the button, run a simulation, copy the
run address, open it in a new tab, press Back.

## Notes for the agent

- **Start by invoking the `frontend-design` skill**, before any code.
- **Routing behind Caddy.** A direct link to `/map` needs the web server to answer with
  `index.html`. Vite's dev server does that already. For the deployed site it is one line in the
  Caddyfile (`try_files {path} /index.html`), which belongs to T-014 (Codex). Do not edit
  `deploy/`. Say in the pull request that the line is needed, and comment on T-014's issue by its
  task id.
- **Find out how run addresses work today** (`web/src/App.tsx`) before moving the map. If they
  are query parameters on `/`, keep reading them on `/` and forward to `/map`.
- **The name is not final.** On 12 November the maintainer said that "WildfireBG" is not
  confirmed (M-22). Take the product name and the site address from one locale key and one
  build variable. No text, image or test repeats the name as a literal. If the name is still
  open when this task is done, ship with "WildfireBG" and say so in the checkpoint.
- **Keep it one page.** No sub-pages, no carousel, no video. The map is the product; the home
  page is the introduction.
- **Bulgarian text** follows the terms of `docs/report/bg/` (ADR-0020). Do not translate numbers
  differently from the Bulgarian report.
- **The smoke test (T-023)** checks that `/` returns 200 and contains the application root
  element. Keep that element.

## Done when

Definition of done holds, the criteria above are met, and the checkpoint names T-053 as next
(T-059 comes after it).
