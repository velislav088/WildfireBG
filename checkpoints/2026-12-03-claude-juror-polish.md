# Checkpoint: 2026-12-03, claude, juror review polish (T-095)

- **Agent:** claude
- **Branch(es):** `fix/T-095-juror-polish`
- **PR(s):** #198

## Done this session

- Method page test counts: `web/src/learn/facts.ts` is now a dated snapshot of `docs/testing.md`
  (3 December, after #197 and counting this PR's tests: 76 engine / 178 API / 170 web / 73 browser
  incl. 14 axe / 34 deployment / 178 scripts, total 709). The drift guard in
  `web/src/test/learn.test.tsx` checks it against one sentence in `docs/submission/readiness.md`
  (and "axe checks in 14 browser tests") instead of the report's 2 December table; the page cites
  `docs/testing.md` only. `docs/presentation/numbers.bg.md` row updated. A later PR that adds tests
  changes `docs/testing.md` but not the snapshot, so the guard does not break other PRs; refresh
  the snapshot by hand when wanted.
- Speed-up qualified: home page "On synthetic test landscapes" / "На синтетични тестови терени"
  (the range covers the generated and the synthetic-01 landscapes, hence the plural); the same
  caveat in `deck/copy.bg.json` (b3, r5, notes), `qa.bg.md` (with Kresna 1.9 s against 5.1 s),
  `numbers.bg.md`, `demo-storyboard.json` (and the regenerated `demo-videos.md`), `outline.md` and
  the Speed row of `readiness.md`. `scripts/docs/deck_facts.py` passes. The deck HTML and the demo
  videos are not rebuilt here.
- `web/public/favicon.svg` (brand mark on a sage-12 tile) and `<link rel="icon">` in
  `web/index.html`; the theme script and its CSP hash are unchanged. `csp.e2e.ts` decodes the icon
  under the production policy and visits the not-found page.
- Not-found page (`web/src/home/NotFound.tsx`, `notFound.json`), title "WildfireBG: Page not found";
  HTTP status unchanged (200).
- Map tab title "WildfireBG: Map"; a row of page links in the map footer (home, guide, how it works,
  method, cluster) and under the `/cluster` header (home, guide, how it works, method, map); a
  "Home page" command in the command menu; "API documentation" (`/docs`) in the home page's Read
  more list.
- Command menu returns focus to its opener on close (e2e test added).
- BG subtitle shortened to "Вижте как вятърът движи пожара" (fits two lines at 360 px);
  "предоставена" agreement fixed.
- Run label shows the id without `run_` (full id in `title` and in the history).
- Budget, deployment build: map 125.251 -> 125.535 KiB of 126; cluster 73.82.

## Decisions made or changed

- none

## Contracts touched

- none

## Blockers and open questions

- The motion deck (from `copy.bg.json`) and the demo videos (from the storyboard) need a rebuild to
  show the new wording.
