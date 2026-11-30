# T-086: speaker script, Bulgarian question bank and number sheet (30 November 2026)

Docs lane, Claude Code. WIL-128 stays In Progress: the two mock sessions need the maintainer.

## Done

- `docs/presentation/speaker-script.bg.md`: the 9:15 talk by slide with a clock, three checkpoints
  (3:00, 5:00, 8:00), transitions, what to cut when behind, what never to cut. The spoken text is the
  motion deck's notes (`deck/copy.bg.json`, PR #163); the script adds timing and rules.
- `docs/presentation/qa.bg.md`: 48 questions in Bulgarian by the regulation's criteria, with sources.
  Part 6 holds the hard ones (what is distributed, why a PostgreSQL queue, a vanishing worker, load,
  home hosting, how many workers now, offline fallback, security, test accounts, personal data, the
  role of the AI agents, how numbers are checked).
- `docs/presentation/numbers.bg.md`: the one-page sheet. Every number was checked against
  `docs/report/report.md`, its appendix, `docs/api.md` and ADR-0023.
- `docs/presentation/mock-sessions.md`: the protocol and the scoring sheet for two sessions.

## Needs the maintainer

- Question 42 (who wrote the code, how the agents were used) is his answer: the facts are in report
  section 8, "Roles". He must read it and say it in his own words.
- Question 36 must be answered from the real state on the day (workers online, address up).
- Two timed mock sessions, at least a day apart.

## Found while writing

- Slide 7 notes in `copy.bg.json` say "заранее записани" (a Russian form); the script uses
  "предварително записани". Fix it in the deck (PR #163).
- Slide 8 shows 90 / 216 / 120 / 73 tests of 29 November; `docs/testing.md` counts definitions, and Vitest
  has more cases since. Say "към 29 ноември" or refresh the numbers from the report.
- Not measured, and the Q&A says so: worker takeover time (T-038), load, a multi-threaded CPU baseline.
