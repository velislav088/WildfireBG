# ADR-0022: The public site runs on the homelab behind a tunnel, for now

- **Status:** Accepted. The domain named in the Context and in section 2 is open again: on 12 November the maintainer said that the project's name is not confirmed (M-22). The rest stands
- **Date:** 2026-11-12
- **Deciders:** velislav088. He decided the host and the domain in the planning session of
  12 November 2026. The way the public reaches the host (section 3) was chosen under the
  delegation he gave in the same session, and he can reverse it in a comment on M-20.
- **Amends:** ADR-0018, sections 1, 2, 3, 4 and 9. Sections 5 to 8 stand.
- **Related:** ADR-0019, M-20 (WIL-93), T-014 (WIL-39), T-023 (WIL-48), T-024 (WIL-49),
  T-047 (WIL-85)

## Context

ADR-0018 put the public site on a rented VM in the EU and rejected the homelab as the host,
because the site would then depend on home power and home internet, and because the homelab was
not reliably reachable on 10 November.

On 12 November:

- The maintainer decided not to rent a VM for now and to use his home server (the homelab with
  the GTX 1660). Tailscale and Docker Engine are already set up on it.
- He chose the domain `wildfirebg.app`.
- The homelab was reached over the tailnet, and the CUDA engine passed its check there
  (`docs/model/benchmarks.md`, "Second GPU").
- A read-only look at the machine showed Docker 29.8.0 with Compose v5.5.1, `ufw` active, about
  9 GB of free memory and 179 GB of free disk. It also runs about ten unrelated containers that
  publish ports on every interface.
- A `.app` domain is on the browsers' HTTPS preload list, so the site must be served over HTTPS
  from the first request.

A home connection usually has a changing address, may sit behind the provider's address
translation, and publishing it in DNS shows where the maintainer lives on the network.

## Decision

### 1. Hosts

| Host | Role | Runs |
|------|------|------|
| **Homelab** (GTX 1660, Ubuntu 24.04) | Public entry point, and the GPU worker that is always there | Docker Compose: `cloudflared`, `caddy`, `api`, `worker-cpu`, `postgres`. One native GPU worker as a systemd service (T-047) |
| **Laptop** (RTX 5050, Windows 11) | Second GPU worker and presentation machine | One native worker process over the tailnet (T-024). The local stack as the offline fallback |

There is no VM. The deployment files stay free of anything that names the host, so the same
files start the site on a VM later.

### 2. Domain

`wildfirebg.app`, registered by the maintainer. It stays configuration (`WILDFIRE_DOMAIN`); the
repository holds no literal use of it outside this ADR and the plan.

### 3. How the public reaches the homelab

- Through a **Cloudflare Tunnel**. A `cloudflared` container in the Compose project opens one
  outbound connection to Cloudflare and receives the site's requests over it. The tunnel's public
  hostname points at `http://caddy:80` on the Compose network.
- No port is opened on the home router, and the home address is not in DNS. The domain's
  nameservers are Cloudflare's (free plan).
- Cloudflare ends HTTPS at its edge with its own certificate. Caddy serves plain HTTP inside the
  Compose network and does not request certificates.
- The tunnel token is a secret. It lives in `deploy/.env` on the homelab
  (`CLOUDFLARE_TUNNEL_TOKEN`), never in git, Linear or a chat.
- The rate limit must still see the real client. Caddy trusts `cloudflared` on the Compose
  network and passes the client address on; the API trusts Caddy (`WILDFIRE_TRUSTED_PROXIES`), as
  in ADR-0018, section 6.

### 4. Ports and firewall on the homelab

- The WildfireBG containers publish **no port** on the LAN or the public interface. Nothing
  collides with the ports the other containers on the machine already use, and no new firewall
  rule is needed.
- PostgreSQL is published on the homelab's tailnet address only (`WILDFIRE_TAILNET_IP`), for the
  laptop worker. With that variable empty it is not published at all. The native GPU worker on
  the homelab connects over the same address or over loopback.
- Docker publishes ports past `ufw`. The rule above therefore does not rely on `ufw` to hide a
  published port: there is none to hide.
- The Compose project has its own name and a fixed subnet that does not overlap the Docker
  networks already on the machine.

### 5. Judging day (replaces ADR-0018, section 9)

1. The homelab serves the public site and computes on its GTX 1660, with its CPU worker as the
   fallback. It stays on at home through the judging window.
2. The laptop may add its RTX 5050 as a worker over the tailnet.
3. The laptop runs the local stack (`docs/demo.md`) as the offline fallback. It needs no network
   and no homelab.
4. The backup demo video (M-11) covers a total failure.

### 6. Review on 24 November

The uptime watch (T-023) records every outage from the day the site is live. On 24 November the
planning session reads those numbers. If the site was down for more than two hours in total, or
the maintainer prefers it, a VM is rented and the same deployment files are started there
(ADR-0018, section 2 gives the specification). The tunnel then points at the VM, so the domain
and the certificate do not change.

## Consequences

- No hosting cost, and no machine to create. M-20 shrinks to the domain, a Cloudflare account and
  a tunnel.
- **The public site is down whenever the homelab, home power or home internet is down.** ADR-0018
  avoided this on purpose. It is accepted for now, with the local stack and the video as
  fallbacks and the review on 24 November.
- The site always has a GPU: the GTX 1660 is in the host. The laptop is no longer needed for a
  GPU run on the public site.
- The site shares a machine with unrelated services. A full disk or a memory spike from them can
  take the site down. The runbook's "The site is down" section lists them as a cause to check.
- A third party (Cloudflare) sees the site's traffic in clear text at its edge. The site has no
  accounts and no personal data beyond client addresses, so this is accepted.
- The reboot and firewall steps need `sudo` on the homelab. Agents work there without `sudo`
  unless the maintainer says otherwise; the steps that need it go to the maintainer.

## Alternatives considered

- **Rent the VM now (ADR-0018 unchanged).** More reliable, about 5 to 7 euro per month. The
  maintainer decided against it for now. It remains the fallback of section 6.
- **Open ports 80 and 443 on the home router and point DNS at the home address.** No third
  party, and Caddy's automatic certificates would work. Rejected: it publishes the home address,
  it fails behind provider address translation or with a changing address, and it exposes a home
  network that already publishes other services.
- **Tailscale Funnel.** Already installed, no account to add. Rejected: it serves only the
  tailnet's own `ts.net` name, not `wildfirebg.app`.
- **Put Cloudflare in front of a VM later instead of now.** Not an alternative but the migration
  path: section 6.
