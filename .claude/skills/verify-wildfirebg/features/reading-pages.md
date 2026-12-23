# Reading pages

Besides the map, the app has a home page and reading pages: a guide to the map, how the model
works, method and validation, and the 2017 Kresna Gorge fire shown in 3D relief. Every page
fits a 360 px phone and links to the others without a full reload. The reading pages have a
skip link from their shared frame; the home page and the not-found page do not.

## Sub-features

- `read-home` shows the project, the disclaimer, **Open the map** and the "Read more" links.
- `read-guide`, `read-how`, `read-method` and `read-kresna` are the four reading pages.
- `read-nav` moves between pages through links and the command menu, without a reload.
- `read-notfound` shows the not-found page, with a map link, for an unknown path.

## How to get to it (user POV)

- Home page links: "Guide: how to use the map", "How the model works", "Method and
  validation", "The Kresna Gorge fire of 2017, in relief".
- Map footer links and the command menu ("Go to").
- Paths `/`, `/guide`, `/how-it-works`, `/method`, `/kresna`.

## Driving it with Playwright

Preconditions:

- The baseline in `README.md` holds.

- **The model each page shows, scripted.** Run
  `node .claude/skills/verify-wildfirebg/scripts/drive-pages.mjs` (add `--locale bg`). It plays the home
  replay to its end (`≈ 3 h`), checks the 0.4 example on `/how-it-works` and the model 0.3 labels on
  `/method` and `/kresna`, and writes screenshots and `summary.json`.
- **Home.** Go to `/`. The **Open the map** link (`home.open`) is visible, and the page made
  no request to `tile.openstreetmap.org`.
- **Each page.** Click each "Read more" link. The URL changes to the page's path, there is
  one `h1`, and `page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)`
  is `0` at a 360 × 780 viewport.
- **Command menu.** On `/map`, press `ControlOrMeta+k`, type "Guide" and press `Enter`.
  The URL is `/guide`.
- **Not found.** Go to `/no-such-page`. The not-found page offers **Open the map**.

## Gotchas

- Vite serves `index.html` with HTTP 200 for every path, so check the page content, not the
  status code.
- The Kresna page loads Three.js and baked relief data. Give it longer than the other pages
  before you take a screenshot.
