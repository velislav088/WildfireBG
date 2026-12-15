# Architecture Decision Records

Each significant decision has one numbered ADR. Decisions are never rewritten. A new
decision that replaces an old one gets a new ADR, and the old one is marked
`Superseded by ADR-XXXX` (or `amended by` when only one clause changes).

Format: Status, Context, Decision, Consequences, Alternatives considered.

## Index

| ADR | Title | Status |
|-----|-------|--------|
| [0001](ADR-0001-record-architecture-decisions.md) | Record architecture decisions | Accepted |
| [0002](ADR-0002-license-gpl-3.md) | License: GNU GPL v3 or later | Accepted |
| [0003](ADR-0003-technology-stack.md) | Technology stack | Accepted |
| [0004](ADR-0004-modular-services-and-contracts.md) | Modular services and versioned contracts | Accepted |
| [0005](ADR-0005-english-repository-and-i18n-ui.md) | English repository, internationalised UI | Accepted, amended by 0020 |
| [0006](ADR-0006-conventional-commits-and-release-notes.md) | Conventional Commits and generated release notes | Accepted |
| [0007](ADR-0007-agent-collaboration-and-handoffs.md) | Agent collaboration, checkpoints and handoffs | Accepted |
| [0008](ADR-0008-cpu-reference-before-cuda.md) | CPU reference engine before CUDA | Accepted |
| [0009](ADR-0009-postgres-job-queue.md) | PostgreSQL as the job queue | Accepted, amended by 0019 |
| [0010](ADR-0010-worker-hosting.md) | Worker hosting: maintainer laptop first | Accepted, amended by 0018 |
| [0011](ADR-0011-deployment-compose-caddy-vm.md) | Deployment: Docker Compose and Caddy on one VM | Superseded by 0018 |
| [0012](ADR-0012-raster-io.md) | Raster I/O: minimal GeoTIFF reader and writer | Accepted |
| [0013](ADR-0013-counter-based-rng.md) | Counter-based random draws for the spread model | Accepted |
| [0014](ADR-0014-landscape-origin.md) | Landscape origin in the landscapes listing | Accepted |
| [0015](ADR-0015-api-engine-device.md) | Engine device policy and optional API device fields | Accepted |
| [0016](ADR-0016-landscape-bounds.md) | Read-only landscape bounds | Accepted |
| [0017](ADR-0017-run-idempotency.md) | Idempotent run creation for 24 hours | Accepted |
| [0018](ADR-0018-deployment-topology.md) | Deployment topology: EU VM, tailnet GPU workers, manual tagged deploys | Accepted, amended by 0022 |
| [0019](ADR-0019-run-outputs-in-postgresql.md) | Run outputs in PostgreSQL, and queue rules for remote workers | Accepted |
| [0020](ADR-0020-bulgarian-competition-deliverables.md) | Competition deliverables are written in Bulgarian | Accepted |
| [0021](ADR-0021-arrival-time-output.md) | Arrival-time output of the engine | Accepted, amended by 0023 |
| [0022](ADR-0022-homelab-host-and-tunnel.md) | The public site runs on the homelab behind a tunnel, for now | Accepted; the domain is open (M-22) |
| [0023](ADR-0023-approximate-time-scale.md) | May the app show approximate minutes for a simulation step? | Accepted (option B) |
| [0024](ADR-0024-arrival-time-in-the-api.md) | The arrival-time raster in the API | Accepted |
| [0025](ADR-0025-public-cluster-telemetry.md) | Public cluster telemetry | Accepted |
| [0028](ADR-0028-request-limits-and-client-keying.md) | Request limits, a queue cap and the client key | Accepted |
| [0029](ADR-0029-real-time-and-wind-series.md) | Real time per step, and wind that changes over time | Accepted, amended twice (11 Dec 2026) |
| [0030](ADR-0030-on-demand-landscapes.md) | Landscapes on demand anywhere in Bulgaria, with pre-built high-risk areas | Proposed |

## Numbers and status lines

- Take the next free number when you open the PR. If `main` gains that number before your PR is
  merged, renumber before merging.
- The body of an accepted ADR is never rewritten. Its **Status** line may be changed to point at
  the ADR that supersedes or amends it, in the same PR as that newer ADR.
