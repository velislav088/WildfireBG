# ADR-0025: Public cluster telemetry

- **Status:** Accepted on 17 November 2026 by the manager (Claude Code, planning role) under the maintainer's delegation of 16 November 2026.
- **Date:** 2026-11-17
- **Deciders:** Accepted by the manager under the maintainer's delegation of 16 November 2026; proposed by Codex.
- **Related:** ADR-0015, ADR-0019, T-064, `docs/api.md`

## Context

The product does not show the distributed system that computes its runs. T-046
records internal worker identity and renews running leases, but idle workers do
not announce themselves. Inferring availability from completed runs would mark
an idle machine offline. ADR-0019 forbids returning `WILDFIRE_WORKER_NAME`, whose
default is the hostname. Public telemetry must have a separate identity.

## Decision

### Identity and persistence

Add optional `WILDFIRE_WORKER_PUBLIC_NAME`, default empty. Empty disables public
registration and leaves run `worker` null; there is no fallback to the internal
name. A configured name is an explicitly public, unique label, 1–48 ASCII letters,
digits, spaces or hyphens, starting with a letter. Reject invalid configured values
at startup. The operator must choose a label without private machine details.
Validation restricts syntax; it cannot determine whether an operator's chosen
label is a private hostname. Document this responsibility in the worker setup.

Add an additive worker registry keyed internally by a random per-process instance
id generated at worker startup, independent of the hostname-based internal name.
Claims snapshot that instance id in a separate internal run column; busy state
joins by that id, never by `runs.worker`. It stores the explicit public name,
last heartbeat and last verified device. A dedicated always-on thread announces
every 15 seconds while idle or executing, including during a blocking engine call.
Use PostgreSQL time for freshness. Keep lease
renewal separate: telemetry failure must never grant or extend a run lease.
Concurrent live registrations with the same public name must not silently merge
machines. The existing holder keeps the name while its heartbeat is under 45 s old;
reject the later registration and log a configuration error. Once the holder is
offline, a new instance may atomically replace its registration. A stale instance
cannot update the replacement's heartbeat or steal a name from a live holder.
Without a successful registration a process may still compute, but its run's
public name is null. Duplicate internal names do not merge instances or busy state.

Capture the public name in run columns when claiming an attempt. Copy verified
device and terminal summary under the same lease-fenced completion transaction
as outputs. Clear the public name on requeue. Never look up historical run
identity through a mutable registry label. Store validated `ensemble_completed`
and `runtime_ms` from a successful engine manifest independently of output blobs,
so retention preserves verified member totals and engine compute medians. Require
a non-negative integer completed count no greater than requested members and a
finite non-negative runtime. Missing or invalid metrics remain unknown, rather
than using requested members or elapsed wall time as measured computation. Retries
count only once on final successful completion. An expired successful run still
counts. Failed runs do not count as computed members.

Device is the actual `cpu` or `cuda:<device name>` from a valid engine manifest,
never an executable path, configured hostname or raw diagnostic. Before a worker
has a verified device, return null; configured `auto` is not an actual device.
Backfill legacy device data only from valid stored manifests. Unknown remains
null; never derive public identity from legacy `runs.worker`.

### Exact contract additions

After acceptance, insert the following two endpoint sections before
`POST /v1/runs` in `docs/api.md`, verbatim:

<!-- BEGIN CLUSTER ENDPOINT CONTRACT -->
### `GET /v1/workers`

Returns `200 {"items":[]}` when no publicly named worker has announced itself.
Otherwise each item has `name` (the explicitly configured public name), `device`
(`cpu`, `cuda:<device name>`, or null until verified), `state` (`online`, `busy`,
or `offline`), `last_seen_at` (UTC timestamp), `heartbeat_age_s` (non-negative
seconds), `offline_since` (UTC timestamp or null), `completed_runs` (non-negative
integer), and `median_run_ms` (non-negative milliseconds or null without successful
runs with a verified runtime). The median uses the engine manifest's `runtime_ms`,
not elapsed run duration; unknown runtimes are excluded. Items are ordered by public name. Only workers seen in the last seven days
are listed. Completion metrics cover retained run records, including successful
runs whose outputs have expired, and exclude failures and abandoned attempts.
Metrics group by the public name captured on each run; renaming a worker starts
a separate public history and does not relabel its earlier runs.

A worker is offline when its heartbeat is at least 45 seconds old;
`offline_since` is `last_seen_at` plus 45 seconds. Otherwise it is busy if it holds
an unexpired lease on a running run, and online if idle. Heartbeats occur every
15 seconds. Responses may be cached for at most five seconds per API process;
therefore stopping a worker is reflected within about a minute.

Only explicitly configured public names are exposed. Internal worker names,
hostnames, addresses, ports, lease tokens and connection strings are never returned.
Unknown device is null rather than a configured device policy. Database failure
returns `503` with `code: service_unavailable`.

### `GET /v1/stats`

Returns `200` with `computed_runs` and `members_simulated` (non-negative integers),
`queue_length` (the number of runs currently queued), and `devices` (an array
ordered by device, with the null device last). Each device item has `device`
(`cpu`, `cuda:<device name>`, or null for unknown legacy data), `computed_runs`,
`members_simulated`, and `share` (that device's computed runs divided by all
computed runs, or zero when there are none). An empty database returns zero counts
and an empty devices array.

Totals count each successful run once, including after output expiry; failed runs
and abandoned attempts contribute nothing. Member totals sum validated
`ensemble_completed` from engine manifests, not requested ensemble sizes; missing
or invalid legacy counts contribute zero members, while their runs still count.
They cover retained run records, not deleted history. Legacy successful runs with unknown device count in the null
device group. Responses may be cached for at most five seconds per API process.
Database failure returns `503` with `code: service_unavailable`.
<!-- END CLUSTER ENDPOINT CONTRACT -->

Append the following paragraph to `GET /v1/runs/{id}`, after its existing optional
device paragraph, verbatim:

<!-- BEGIN RUN TELEMETRY CONTRACT -->
`worker` is the public name captured by the worker that claimed the current attempt,
or null when no public name was configured or the run predates public telemetry.
It never contains the internal worker name. While queued, `queue_position` is a
one-based position ordered by `created_at`, then `id`; it is omitted in all other
states. Position describes queue order, not a promise of claim order: workers may
serve different landscapes and have different claim delays. Requeued runs have
null `worker` until claimed again.

`queue_wait_ms`, `run_duration_ms`, and `total_duration_ms` are non-negative
milliseconds, or null until the corresponding timestamps exist. Queue wait is
from creation to the current attempt's start; run duration is from that start to
finish; total duration is from creation to finish, including earlier attempts.
Every terminal run (`succeeded`, `failed`, or `expired`) has all three timings when
its timestamps are available. For a terminal run that never started, queue wait
equals total duration and run duration is zero. Legacy rows missing timestamps
return null timings. Run duration includes lease-expiry detection for an abandoned
final attempt; it is elapsed time, not measured engine compute time.

The existing optional `device` field keeps its manifest-based semantics: it is
omitted when the manifest is unavailable, including after output expiry. The
retained device summary feeds cluster statistics only; it does not change this
field's existing presence rules.
<!-- END RUN TELEMETRY CONTRACT -->

No other contract, error code, engine output or scheduling rule changes.

## Consequences

- One registry migration and summary columns are needed. Use the next free migration
  number after checking main; do not assume the reserved T-052 number is available.
- Clients can show idle machines and total work without private topology details.
- Device is initially unknown until a real run verifies it. Two-machine acceptance
  evidence must include one completed run on each machine.
- Heartbeat timestamps expose when a publicly named machine is available, including
  laptop availability for up to seven days. Acceptance includes this public
  presence disclosure; no private network identity is needed to expose presence.
- A five-second cache bounds polling load but is not a lifetime aggregation strategy.
  Index summary queries and test that retention does not change aggregate counts.
- Structured response allowlists and adversarial privacy tests must cover metadata,
  workers, stats, manifests and errors, including hostname-valued internal names.
- This ADR does not authorize exposing a raw manifest containing private paths or
  diagnostics. Inspect the existing manifest-serving surface during implementation;
  record any contract incompatibility before changing that surface.

## Alternatives considered

- Infer workers from run leases: smaller change, but cannot identify idle availability.
- Query machines directly: needs host details and credentials on the API and introduces
  per-request network failures. Workers already have a database connection.
- Reuse the internal worker name: forbidden by ADR-0019 and unsafe by default.
- Add a metrics service: extra deployment and credentials for two GPU workers; unnecessary.

## Acceptance and verification

Before changing the contract, the manager or maintainer accepts this exact text
on the pull request and the Status records who accepted it and when. The manager's
authority comes from the delegation of 16 November; authors cannot self-accept.
Implementation remains in the same task branch and pull request.

Prove heartbeat/offline/cache boundaries with controlled timestamps, idle and busy
states with database integration tests, and lease fencing under retry and stale
completion. Test duplicate public labels and duplicate internal names with distinct
instance ids, stale-instance takeover, unset names, legacy rows, retention,
queue ties, aggregate device shares and failure timing. Assert that deliberate
private identity sentinels appear in none of the public responses. Update mocked
routes and run the API module checks and Playwright. Finally record two-machine
evidence; unit tests cannot establish that criterion.
