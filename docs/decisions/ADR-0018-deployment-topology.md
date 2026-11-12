# ADR-0018: Deployment topology: EU VM, tailnet GPU workers, manual tagged deploys

- **Status:** Accepted, amended by ADR-0022 (sections 1, 2, 3, 4 and 9: the host is the homelab, not a VM)
- **Date:** 2026-11-10
- **Deciders:** velislav088 (decision M-04 delegated to the CTO role in the planning session of
  10 November 2026)
- **Supersedes:** ADR-0011
- **Amends:** ADR-0010 (the "Judging window" clause only)
- **Related:** ADR-0009, ADR-0015, ADR-0019, M-04 (WIL-31), T-014 (WIL-39), T-023 (WIL-48),
  T-024 (WIL-49), `docs/deploy-handoff.md`

## Context

ADR-0011 proposed Docker Compose and Caddy on one VM and left the provider, the domain and the
connection of the GPU worker open. Since then:

- The DigitalOcean credit that M-04 mentioned has expired. It is not part of the plan.
- The maintainer requires hosting in an EU region or in Bulgaria.
- The maintainer can register a domain on `.me`, `.tech`, `.app`, `.live`, `.dev` or `.software`
  through Namecheap or Name.com.
- The maintainer decided on 10 November that the backup GPU is the homelab GTX 1660 (`sm_75`),
  and that no GPU is rented for now. A backup demo video is also acceptable.
- The maintainer already runs a Tailscale tailnet that reaches the homelab.
- `docs/deploy-handoff.md` found four gaps in `api/` for a worker that runs on another machine.
  ADR-0019 decides those.

## Decision

### 1. Hosts

| Host | Role | Runs |
|------|------|------|
| **VM** | Public entry point, always on | Docker Compose: `caddy`, `api`, `worker-cpu`, `postgres` |
| **Laptop** (RTX 5050, Windows 11) | Primary GPU worker and presentation machine | One native worker process, `WILDFIRE_ENGINE_DEVICE=auto` |
| **Homelab** (GTX 1660, Linux) | Backup GPU worker | One worker as a systemd service, `WILDFIRE_ENGINE_DEVICE=auto` |

The site works with the VM alone. GPU workers are optional and may come and go at any time.

### 2. VM

- Any x86-64 Linux VM in an **EU region or in Bulgaria** with at least 2 vCPU, 4 GB of memory,
  40 GB of disk and a public IPv4 address. Operating system: Ubuntu 24.04 LTS.
- Recommended: a Hetzner Cloud shared-vCPU cost-optimised server (the CX23 class) in Germany or
  Finland. Expected cost is about 5 to 7 euro per month before VAT; check the price on the order
  page. Any provider that meets the specification is acceptable. Nothing in the repository
  depends on the provider.
- The maintainer creates the VM and pays for it (M-20). Agents never create accounts or buy
  services.

### 3. Domain and HTTPS

- One domain, registered by the maintainer on a TLD he has access to. Recommended: `.app`
  (HTTPS is forced by the browser preload list, which suits Caddy's automatic certificates).
- A DNS `A` record points the domain at the VM's IPv4 address.
- The domain is configuration (`WILDFIRE_DOMAIN`), never a literal in the repository.
- Caddy serves the static web build at `/` and proxies `/v1/*` to the API on the same origin.

### 4. How GPU workers reach the queue

- The VM, the laptop and the homelab join the maintainer's **Tailscale tailnet**.
- PostgreSQL on the VM listens on the Compose network and on the VM's tailnet address only. It is
  never published on the public interface. The provider firewall and the host firewall allow
  inbound 80 and 443 only; SSH is reached over the tailnet.
- A remote worker opens one outbound PostgreSQL connection over the tailnet. It needs no other
  port, no shared directory and no HTTP endpoint (ADR-0019 stores outputs in PostgreSQL).
- Remote workers use a separate database role, `wildfire_worker`, with only the privileges the
  worker needs. Its password is stored outside git on each worker machine.

An HTTPS claim endpoint was rejected: it adds routes, authentication and a contract change for no
gain over a private network the maintainer already uses.

### 5. CPU fallback and GPU preference

- The VM always runs one CPU worker, so a run succeeds when no GPU worker is online.
- GPU workers are preferred by a claim delay on the CPU worker (ADR-0019): the CPU worker claims
  a run only after it has waited a few seconds in the queue.

### 6. Public limits

The defaults in `.env.example` stay: 30 submissions per hour per client address, ensemble size at
most 2000, grid side at most 512, request body at most 65536 bytes. `WILDFIRE_TRUSTED_PROXIES` is
set to Caddy's address on the Compose network so the rate limit sees the real client.

### 7. Releases and deploys

- Only tagged commits on `main` (`v*`, created through the existing release workflow) are deployed.
- Deploys are **manual**: the maintainer runs one script on the VM (`deploy/update.sh <tag>`), which
  checks out the tag, builds the images on the VM, runs the database migration and restarts the
  services. Rollback is the same script with the previous tag.
- There is no registry, no deploy job in GitHub Actions and no deploy secret in GitHub. This
  replaces the "GitHub environment approval" step proposed in ADR-0011: one operator, one command.
- CI builds the images on every pull request that touches them, to catch a broken build early.

### 8. Landscapes on every host

- Each host that runs the API or a worker has the same landscape directories (`synthetic-01` and
  `kresna`). Rasters are never in git; the committed `manifest.json` of each landscape pins their
  SHA-256 checksums.
- A host builds the rasters with the scripts in `scripts/data/` and then verifies the checksums
  against the committed manifest. If a rebuilt raster differs on another platform, the rasters
  are copied from a host where they verify. The manifest is the authority.

### 9. Judging day (amends ADR-0010)

The "Judging window" clause of ADR-0010 (rent a GPU if the laptop is unreliable) is replaced:

1. The VM and its CPU worker serve the public site whatever happens to the other machines.
2. The homelab GTX 1660 worker stays on at home during the judging window, so the public site has
   a GPU that does not depend on the presentation laptop.
3. The laptop runs the local stack (`docs/demo.md`) as the offline fallback, and may also run a
   GPU worker.
4. The backup demo video (M-11) covers a total failure.

No GPU is rented. Revisit only if both GPU machines are unusable by 24 November.

## Consequences

- One VM is a single point of failure for the public site. Accepted for a tournament demo;
  the local stack and the video are the fallbacks.
- The public site never depends on a machine at the maintainer's home being on.
- The laptop and the homelab hold a database credential with limited privileges. Losing a
  machine means rotating one password.
- Deploys need the maintainer at a terminal. Accepted: he is the only operator, and the freeze on
  1 December leaves few deploys.
- Building images on a 2 vCPU VM takes a few minutes per deploy.

## Alternatives considered

- **DigitalOcean with the Student Pack credit.** The credit has expired.
- **Hosting on the homelab through a tunnel.** No VM cost, but the public site would depend on
  home power and home internet, and the homelab is not reliably reachable today.
- **A managed platform (Render, Fly.io, Railway).** Rejected in ADR-0011 for the same reasons.
- **A container registry and an automated deploy job.** More secrets and more moving parts than
  one operator needs for a handful of deploys.
- **A rented GPU.** Costs money and adds a third environment; the GTX 1660 covers the risk.
