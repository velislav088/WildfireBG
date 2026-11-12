# SPDX-License-Identifier: GPL-3.0-or-later
"""Validate deployment configuration without printing secret values."""

import ipaddress
import os


def validate(env: dict[str, str]) -> list[str]:
    profiles = []
    subnet = ipaddress.ip_network(env.get("WILDFIRE_COMPOSE_SUBNET", "172.30.84.0/24"))
    dynamic = ipaddress.ip_network(
        env.get("WILDFIRE_COMPOSE_DYNAMIC_RANGE", "172.30.84.128/25")
    )
    caddy = ipaddress.ip_address(env.get("WILDFIRE_CADDY_ADDRESS", "172.30.84.2"))
    tunnel = ipaddress.ip_address(env.get("WILDFIRE_TUNNEL_ADDRESS", "172.30.84.3"))
    if not dynamic.subnet_of(subnet) or caddy == tunnel:
        raise ValueError(
            "Dynamic pool must be inside subnet and proxy addresses must differ"
        )
    for address in (caddy, tunnel):
        if (
            address not in subnet
            or address in dynamic
            or address
            in (
                subnet.network_address,
                subnet.broadcast_address,
                subnet.network_address + 1,
            )
        ):
            raise ValueError(
                "Proxy addresses must be usable fixed subnet addresses outside the dynamic pool"
            )
    tailnet = env.get("WILDFIRE_TAILNET_IP", "")
    if tailnet:
        if ipaddress.ip_address(tailnet) not in ipaddress.ip_network("100.64.0.0/10"):
            raise ValueError("WILDFIRE_TAILNET_IP must be a Tailscale IPv4 address")
        profiles.append("tailnet")
    bind = ipaddress.ip_address(env.get("WILDFIRE_HTTP_BIND", "127.0.0.1"))
    if not bind.is_loopback and bind not in ipaddress.ip_network("100.64.0.0/10"):
        raise ValueError(
            "WILDFIRE_HTTP_BIND must be loopback or a Tailscale IPv4 address"
        )
    domain = env.get("WILDFIRE_DOMAIN", "")
    token = env.get("CLOUDFLARE_TUNNEL_TOKEN", "")
    if domain or token or tailnet or not bind.is_loopback:
        password = env.get("POSTGRES_PASSWORD", "local-only-change-me")
        if len(password) < 24 or password == "local-only-change-me":
            raise ValueError(
                "Set POSTGRES_PASSWORD to at least 24 random URL-safe characters"
            )
    if domain or token:
        if not domain or not token:
            raise ValueError("Set both WILDFIRE_DOMAIN and CLOUDFLARE_TUNNEL_TOKEN")
        if env.get("WILDFIRE_PUBLIC_ORIGIN") != "https://" + domain:
            raise ValueError(
                "WILDFIRE_PUBLIC_ORIGIN must be https:// plus WILDFIRE_DOMAIN"
            )
        profiles.append("public")
    return profiles


if __name__ == "__main__":
    try:
        print(" ".join(validate(dict(os.environ))))
    except ValueError as exc:
        raise SystemExit(str(exc)) from None
