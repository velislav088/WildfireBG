# Checkpoint: 2026-11-09, claude, redesign v2

## Hallmark design skill: read this first

**Did it install?** Yes, at commit `407fa68` of `nutlope/hallmark` (v2.0.0, MIT). It is
installed globally for Claude Code only, at `~/.claude/skills/hallmark`. The installer was the
Vercel `skills` CLI, pinned at 1.7.6:
`npx skills@1.7.6 add nutlope/hallmark -g -a claude-code -y`. The installed files are identical
to the commit I reviewed. Nothing was installed into the repository.

**What I read before running it.** I read `SKILL.md` and every script, and grepped the large
ones (`sloplint.mjs` is 231 KB, so I grepped it rather than reading it line by line).

- **Nothing runs on install.** There is no telemetry, no hidden network call, and no
  `postinstall`. The `skills` CLI has no install-time scripts either.
- **`scripts/install-hook.mjs`** adds a lint hook to `.claude/settings.json`: `~/.claude` with
  `--global`, or the project folder without it. It runs only when someone runs it. **I did not
  run it.**
- **`scripts/imagegen.mjs`** sends prompts to Together AI when `TOGETHER_API_KEY` is set. That
  variable is not set on this machine, so it cannot send anything.
- **`scripts/theme.mjs photos --save`** downloads only from Wikimedia Commons.
- **`capture.mjs` and `sloplint --render`** look for Puppeteer and run `npm root -g` to find it.
  I did not use `--render`.
- **The `skills` CLI's own risk panel** rated the skill "Gen: Med Risk, Socket: 0 alerts, Snyk:
  Low Risk".

**How it was used.** As guidance, in its "app screen" mode (`references/flow.md`). I ran its
linter, `sloplint --scope app`, on the web app before and after.

- Before: 3 FAIL, 7 REFLEX, 4 WARN.
- After: 1 FAIL (the stamp, rejected on purpose) and 2 WARN that I judged and kept.

**Kept, and why:**

- **Every colour through a token.** Two literals moved into tokens: the legend edge and the
  marker ring.
- **The 4 px spacing scale.** Six off-scale values were fixed.
- **Press (`:active`) states on buttons**, and motion tokens (`--dur-micro`, `--dur-short`,
  `--dur-long` and the easings). Only transform, opacity or a grid row animate.
- **`text-wrap: balance` on headings, and `overflow-x: clip` on `html` and `body`.**
- **A hairline error box instead of a side stripe.** The stripe is a known template habit.
- **A static `<title>`, a meta description, and a no-script message.**
- **The app-screen rules:**
  - skeletons in the shape of what is coming
  - undo for destructive actions
  - a standard command palette whose field keeps focus
  - no toast for a success the user can see
- **The `100vw` overflow fix** on the command dialog.

**Rejected, and why:**

- **The Hallmark stamp comment on line 1 of the CSS.** It is tool branding in our source, and it
  adds nothing for a reader.
- **Theme dealing and the `tokens.css`/`base.css` scaffold.** Hallmark's own rule is that a
  `DESIGN.md` is a locked system that overrides it. `web/DESIGN.md` is that system.
- **Image generation and the photo library.** This is a map tool with no photographs, and image
  generation sends data to a third party.
- **The edit-time lint hook.** It changes the Claude Code settings, and it is not needed.
- **`--render` screenshots through Puppeteer.** We already have Playwright, and it would be a
  second browser stack.
- **Two warnings, judged and kept.**
  - The hairline plus shadow on the toast stays: the edge carries it in dark mode.
  - The "success with no request" warning is a false positive: it flags the step markers'
    `is-done` class.

## Summary

- **Agent:** claude
- **Session length:** about 2 hours
- **Branch(es):** `feat/T-041-frontend-redesign` (PR #79, new commits) and this checkpoint
  branch
- **PR(s):**
  - **#79:** updated. CI is green (GPU skipped by design). **Not merged:** it waits for the
    maintainer's screenshot approval.
  - The checkpoint PR.

## Items from the session brief

| #   | Item                                                     | Status                                                                                                                                                                                                                                             |
| --- | -------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1   | Hallmark                                                 | **Done.** See the top of this file.                                                                                                                                                                                                                |
| 2   | Skeleton loaders (landscape list, result panel)          | **Done.**                                                                                                                                                                                                                                          |
| 2   | Optimistic updates with rollback                         | **Skipped.** No UI state is saved to a server: layer opacity and language are local and apply at once, so there is nothing to roll back. The pattern fits the first setting that is ever saved to the API.                                       |
| 2   | Command menu (Ctrl/Cmd+K)                                | **Done.** Commands for landscape, wind speed and direction, run, clear and language. A map button opens it too.                                                                                                                                  |
| 2   | Shortcut hints in menus and tooltips                     | **Done.** In the menu, on Run (Ctrl+Enter) and on Undo (Ctrl+Z), with `aria-keyshortcuts` and a title. Hidden on phones.                                                                                                                         |
| 2   | Undo toast                                               | **Done.** For clear, a landscape change under a result, and a new run over a result. Undo restores without running again.                                                                                                                        |
| 2   | Stale-while-revalidate for landscape metadata            | **Done.** `localStorage`, up to 7 days old, guarded for blocked storage.                                                                                                                                                                         |
| 2   | Pre-render the static shell                              | **Done**, by hand in `index.html`. It has the same grid with skeletons and no language-specific text. Vite has no SSR here.                                                                                                                      |
| 2   | Blur-hash or colour placeholders                         | **Partly done.** Map tiles have a colour placeholder. Blur-hash is **skipped**: there is no image preview, and the overlay is decoded in the browser in milliseconds.                                                                            |
| 2   | View transitions with a reduced-motion fallback          | **Done.** They cross-fade clear, undo and landscape changes.                                                                                                                                                                                     |
| 2   | Swipe-to-dismiss on the mobile sheet, with keyboard close | **Done.** A swipe on the handle hides the sheet. A map button (`aria-expanded`) hides it and brings it back.                                                                                                                                    |
| 2   | Interruptible animations                                 | **Done.** CSS transitions only. The sheet reversed mid-way was measured.                                                                                                                                                                         |
| 2   | Predictive back                                          | **Done.** One history entry while the command menu, or a sheet the user reopened, is open. The sheet as first shown adds none, so Back still leaves the page as before.                                                                          |
| 2   | Hit slop of at least 44 px                               | **Done.** The 44 px minimum stays, and touch screens get 6 px of extra hit area on small controls.                                                                                                                                               |
| 2   | Safe-area insets                                         | **Done** (`viewport-fit=cover` and `env()`).                                                                                                                                                                                                     |
| 2   | Tabular numbers                                          | **Done.** Set for the whole document.                                                                                                                                                                                                             |
| 2   | Balanced headlines                                       | **Done.**                                                                                                                                                                                                                                         |
| 2   | Squircle corners with a fallback                         | **Done** (`@supports (corner-shape: squircle)`).                                                                                                                                                                                                 |
| 2   | Diagonal safe area on hover menus                        | **Skipped.** The app has no hover menus or submenus.                                                                                                                                                                                             |
| 3   | Lighthouse mobile ≥ 90                                   | **Done.** Median 91, against 87 before. The numbers are in the PR body.                                                                                                                                                                          |
| 3   | No animation under 50 fps                                | **Done**, but the view transitions only just pass. Everything else runs at 60 fps. The view transitions average 51.6 and 53 fps, with one 33 ms frame where the browser snapshots the page.                                                     |
| 3   | No layout shift on load                                  | **Done.** CLS 0.000 in four of five runs and 0.001 in one, against 0.018 before.                                                                                                                                                                 |
| 3   | First-screen JS budget in `web/DESIGN.md`                | **Done.** 120 KiB gzip, against a measured 115.7 KiB. Check it with `npm run check:budget`.                                                                                                                                                      |
| 3   | Respect `prefers-reduced-motion` everywhere              | **Done.**                                                                                                                                                                                                                                         |
| 4   | Grid bounds on the map                                   | **Blocked** on Codex: no bounds field has been posted on WIL-34. I asked there for the name and shape. The current behaviour is kept: the map fits the box computed from the origin and size.                                                    |
| 5   | Screenshots                                              | **Done.** `docs/demo/screenshots/redesign-v2/` has 16 before and 26 after, posted on WIL-74 with a request for approval.                                                                                                                        |
| 6   | Tests                                                    | **Done.** New Playwright specs for the command menu, the undo toast and the phone sheet. New unit tests for the landscape cache. CI is green.                                                                                                    |

## Decisions made or changed

- ADR: none.
- **The map's keyboard help** now appears on `:focus-visible` instead of `:focus-within`, so a tap
  on a map button does not cover the map. It is always in the accessibility tree, as T-021
  required.
- **New buttons come after the map in the DOM:** the command button, the sheet toggle and the
  Clear result button, which follows the opacity slider. The T-021 Tab order is unchanged and its
  test passes unmodified.

## Contracts touched

- `docs/engine-interface.md`: none
- `docs/api.md`: none
- `config/spread_model.yaml`: none

## Tests and checks

- `npm run lint`, `npm run typecheck`, `npm run check:locales` (90 keys), `npm test -- --run` (42
  passed) and `npm run build` all pass.
- **Playwright: 31 passed.** The 22 existing tests pass unchanged, and 9 are new.
- **CI on #79 is green.** The GPU job is skipped by design.
- **Measured numbers:**
  - Lighthouse: before and after, on the same machine.
  - Bundle sizes.
  - Frame timing.

  They are in the PR #79 body, as the brief asked.

## Blockers and open questions

- **WIL-74:** the maintainer's approval of the screenshots. #79 must not be merged before it.
- **WIL-34:** the name and shape of the bounds field (Codex).

## Proposals outside scope

- **CI step:** Codex could run `npm run check:budget` after `npm run build` in the web job. I
  suggested it in a PR comment and did not change CI.

## Next three actions

1. **[maintainer] [WIL-74 T-041]** Review the redesign v2 screenshots and approve or comment on
   #79.
2. **[claude] [WIL-74 T-041]** Merge #79 once it is approved and green, then restore the Linear
   states if the integration closes issues.
3. **[claude] [WIL-34 T-018]** When Codex posts the bounds field, fit the map to it. Keep the
   computed box as the fallback.

## Notes for the next session

- **Retaking screenshots:**
  `SHOTS_PREFIX=after npx playwright test -c playwright.screens.config.ts`. It writes to
  `$SHOTS_DIR`, which defaults to `redesign-v2`.
- **Reducing them to 256 colours:** use Pillow (installed for the user, not the repo).
- **Lighthouse method:**
  - Build the demo without `VITE_API_BASE_URL` into a separate folder; a running preview locks
    `dist/` on Windows.
  - Serve it with `vite preview --outDir`.
  - Run `lighthouse@13.6.0` with `CHROME_PATH` set to Playwright's Chromium, five runs, and take
    the median.
- **The frame-rate script** is not in the repo. It measures `requestAnimationFrame` gaps around
  each animation in headless Chromium.
