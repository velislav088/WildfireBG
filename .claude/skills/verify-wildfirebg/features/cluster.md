# Cluster page

The cluster page shows the machines that compute simulations (a home-server graphics card, a
laptop graphics card, a processor as backup), their state, and totals: simulations
finished, simulated fires and simulations waiting. It refreshes itself without a reload.

## Sub-features

- `cluster-cards` shows one card per machine that reported in, with its state.
- `cluster-totals` shows "Computed so far": finished runs, simulated fires, waiting runs.
- `cluster-empty` shows "No machine has reported in" when no machine has a public name.
- `cluster-down` shows an alert with **Try now** when the API is down, and recovers.

## How to get to it (user POV)

- Home page: "Watch the cluster compute".
- The footer link "Cluster page" on the map.
- The command menu on the map: "Cluster page".
- Go to `/cluster` directly.

## Driving it with Playwright

Preconditions:

- The baseline in `README.md` holds.
- Note `GET /v1/stats` before the journey.

- **Open.** Go to `/cluster`. `getByRole('heading', { level: 1 })` has the text of
  `cluster.title` ("The cluster").
- **Totals.** Make one run with `drive-run.mjs`. On `/cluster`, without a reload, "Simulations
  finished" goes up by one and "Simulated fires" by 500.
- **Empty state.** With only the native worker, the machines section says "No machine has
  reported in". `GET /v1/workers` returns `{"items":[]}`.

## Gotchas

- The native demo's worker has no public name, so it never gets a card. On 15 Dec the probe
  saw the empty message and "Not on their cards: 4". Cards need a remote worker
  (`docs/runbook.md`, "Remote laptop worker"). Without one, report `cluster-cards` as not
  verified, and give that reason.
- Do not stop the API to test `cluster-down` on a shared instance. Only do it on this
  checkout's demo, and run `demo.ps1 stop` and then `start` afterwards.
