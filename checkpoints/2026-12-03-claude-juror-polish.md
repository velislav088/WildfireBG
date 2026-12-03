# Checkpoint: 2026-12-03, claude, juror review polish (T-095)

- **Agent:** claude
- **Branch(es):** `fix/T-095-juror-polish`
- **PR(s):** opened this session

## Done this session

- Method page test counts: `web/src/learn/facts.ts` is now a dated snapshot of `docs/testing.md`
  (3 December: 76 / 178 / 165 / 72 browser incl. 13 axe / 34 / 178, total 703, counting this PR's
  tests). The drift guard in `web/src/test/learn.test.tsx` checks it against one sentence in
  `docs/submission/readiness.md` (and "axe checks in 13 browser tests") instead of the report's
  2 December table; the page cites `docs/testing.md` only. `docs/presentation/numbers.bg.md` row
  updated. A later PR that adds tests changes `docs/testing.md` but not the snapshot, so the guard
  does not break other PRs; refresh the snapshot by hand when wanted.
- Home page speed-up now says "On synthetic test landscapes" (EN) and "На синтетични тестови
  терени" (BG); the range covers the generated and the synthetic-01 landscapes, hence the plural.
- `web/public/favicon.svg` (brand mark on a sage-12 tile) and `<link rel="icon">` in
  `web/index.html`; the theme script and its CSP hash are unchanged. `csp.e2e.ts` decodes the icon
  under the production policy and visits the not-found page.
- Not-found page (`web/src/home/NotFound.tsx`, `notFound.json`), title "WildfireBG: Page not found";
  HTTP status unchanged (200).
- Map tab title "WildfireBG: Map"; footer row of page links on `/map` (home, guide, how it works,
  method, cluster) and a "Home page" command in the command menu; "API documentation" (`/docs`) in
  the home page's Read more list.
- Command menu returns focus to its opener on close (e2e test added).
- BG subtitle shortened to "Вижте как вятърът движи пожара" (fits two lines at 360 px);
  "предоставена" agreement fixed.
- Run label shows the id without `run_` (full id in `title` and in the history).
- Budget, deployment build: map 125.251 -> 125.525 KiB of 126.

## Decisions made or changed

- none

## Contracts touched

- none

## Blockers and open questions

- `/cluster` header: not changed (web/src/cluster/ belongs to another agent). Its brand is already
  a link to the home page; a visible text link there needs a change in `Cluster.tsx`.
- Presentation files (`deck/copy.bg.json`, `qa.bg.md`, storyboard) still quote 9.8 to 13.4x
  without "synthetic landscapes"; not changed here.
