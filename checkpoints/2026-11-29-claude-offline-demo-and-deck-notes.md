# Checkpoint: 2026-11-29, claude, offline demo test and deck notes

- **Agent:** claude
- **Session length:** about 1 hour
- **Sprint:** 2
- **Branch(es):** `docs/readme-offline-note`, `docs/deck-speaker-notes`
- **PR(s):** #158 (README), this one (deck notes)

## Done this session

- **Offline test of the one-command demo from a clean clone of `main`** (`00073d5`, fresh `git clone`,
  README setup followed line by line, `.env` with only `PG_BIN`). Setup took about 2 minutes (venv and
  API 53 s, `npm ci` 5 s, engine build 46 s); `demo.ps1 start` was ready in 12 s. With every request that
  is not to 127.0.0.1 blocked, a run took 4.5 s, the time slider played through, and there were no browser
  errors. Only the OpenStreetMap tiles failed (a, b, c.tile.openstreetmap.org): offline the map is a
  plain grey square with the overlay on it.
- Found and documented in the README (#158): the Kresna tile is not in git, the first engine build
  downloads `nlohmann_json`, and the map background needs the internet.
- **Deck speaker notes.** The time labels added up to 13:15, but the spoken text takes about 6:24 at
  120 words a minute (about 8:45 with the unscripted demo). The labels are now realistic and carry a
  running total (slides 1 to 12 add up to 8:40, inside the nine minutes of talk). The demo slide has a
  step-by-step script with the time slider and the offline fallback. A typo is fixed. No slide text
  changed; the deck still has 14 slides and no `[TODO]`.

## Decisions made or changed

- none

## Contracts touched

- `docs/engine-interface.md`: none
- `docs/api.md`: none
- `config/spread_model.yaml`: none

## Tests and checks

- `python scripts/docs/build_pptx.py`: 14 slides, 0 markers, every slide 1 to 12 has a label.
- The offline check is a throwaway Playwright script, not in the repository.

## Blockers and open questions

- The Bulgarian notes are the maintainer's to approve and edit (M-12).
- Not tested: whether Chrome serves cached map tiles when the connection drops after a first online
  visit. The README says so.

## Proposals outside scope

- none

## Next three actions

1. [maintainer] Read the notes aloud once with a timer; adjust the deck in his own words (M-12).
2. [claude] A mock defence with the maintainer (T-086).
3. [maintainer] Open the map once online around Kresna before the defence, and print the paper folder.
