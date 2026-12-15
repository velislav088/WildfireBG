# Run history

After each run the panel says when, where (which machine) and how long the run took, and a
"Recent runs" list keeps the last five runs of this browser session. Choosing an entry draws
its result again without computing anything.

## Sub-features

- `history-line` shows the result line: computed time, device and duration.
- `history-list` shows the region "Recent runs" with up to five buttons, newest first.
- `history-redraw` draws an older run again from the list, with no new `POST /v1/runs`.
- `history-reload` keeps the list after a page reload in the same tab.

## How to get to it (user POV)

- On `/map`, after at least one successful run, in the side panel under the result.

## Driving it with Playwright

Preconditions:

- The baseline in `README.md` holds.
- Use **one** page for the whole journey. The list lives in that tab's `sessionStorage`.

- **Make two runs.** Run the steps of `run-simulation.md` twice on the same page with
  different winds. Record both ids from the `POST /v1/runs` responses.
- **List.** `getByRole('region', { name: history.title })` ("Recent runs") contains two
  buttons.
- **Redraw.** Click the older entry's button. The overlay changes, the panel shows the older
  run's wind, and the requests list has a `GET /v1/runs/{older id}` but no new POST.
- **Reload.** Call `page.reload()`. The region still lists both runs.

## Gotchas

- A new browser context, or a new tab, starts with an empty list. The probe on 15 Dec found
  0 entries in a fresh context after four runs.
- The runs of the native demo have `worker: null` and `device: cpu`, so the line names the
  processor, not a named machine.
