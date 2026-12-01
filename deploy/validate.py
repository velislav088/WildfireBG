# SPDX-License-Identifier: GPL-3.0-or-later
"""Validate deployment configuration without printing secret values."""

import ipaddress
import os
import re
from urllib.parse import urlsplit

DEMO_PASSWORD = "local-only-change-me"
DEFAULT_GATEWAY = "172.30.84.1"
TAILNET = ipaddress.IPv4Network("100.64.0.0/10")
PLACEHOLDER = re.compile(
    r"(?:change|replace)me|replacewith|placeholder|"
    r"^(?:your|example|dummy|sample|test|insert|set|notareal).*(?:password|token|secret)"
)


def is_placeholder(secret: str) -> bool:
    simplified = re.sub(r"[^a-z0-9]", "", secret.lower())
    return len(set(simplified)) <= 1 or bool(PLACEHOLDER.search(simplified))


def origin_scheme(value: str) -> str:
    error = "WILDFIRE_PUBLIC_ORIGIN must be an HTTP or HTTPS origin without a path"
    try:
        origin = urlsplit(value)
        port = origin.port
    except ValueError:
        raise ValueError(error) from None
    if (
        origin.scheme not in ("http", "https")
        or not origin.hostname
        or origin.username is not None
        or value != f"{origin.scheme}://{origin.netloc}"
        or any(char.isspace() for char in value)
        or port == 0
    ):
        raise ValueError(error)
    return origin.scheme


def validate(env: dict[str, str]) -> list[str]:
    profiles = []
    subnet = ipaddress.IPv4Network(env.get("WILDFIRE_COMPOSE_SUBNET", "172.30.84.0/24"))
    dynamic = ipaddress.IPv4Network(
        env.get("WILDFIRE_COMPOSE_DYNAMIC_RANGE", "172.30.84.128/25")
    )
    gateway_setting = env.get("WILDFIRE_COMPOSE_GATEWAY", "")
    gateway = (
        ipaddress.IPv4Address(gateway_setting)
        if gateway_setting
        else subnet.network_address + 1
    )
    if not gateway_setting and str(subnet) != "172.30.84.0/24":
        # Compose pins the bridge gateway (Docker would otherwise pick a different address when an
        # ip_range is set), so a custom subnet needs its own gateway.
        raise ValueError(
            "Set WILDFIRE_COMPOSE_GATEWAY when WILDFIRE_COMPOSE_SUBNET is changed"
        )
    caddy = ipaddress.IPv4Address(env.get("WILDFIRE_CADDY_ADDRESS", "172.30.84.2"))
    tunnel = ipaddress.IPv4Address(env.get("WILDFIRE_TUNNEL_ADDRESS", "172.30.84.3"))
    if not dynamic.subnet_of(subnet) or len({gateway, caddy, tunnel}) != 3:
        raise ValueError(
            "Dynamic pool must be inside subnet and gateway/proxy addresses must differ"
        )
    for address in (gateway, caddy, tunnel):
        if (
            address not in subnet
            or address in dynamic
            or address in (subnet.network_address, subnet.broadcast_address)
        ):
            raise ValueError(
                "Gateway and proxy addresses must be usable fixed subnet addresses outside the dynamic pool"
            )
    tailnet = env.get("WILDFIRE_TAILNET_IP", "")
    if tailnet:
        if ipaddress.ip_address(tailnet) not in TAILNET:
            raise ValueError("WILDFIRE_TAILNET_IP must be a Tailscale IPv4 address")
        profiles.append("tailnet")
    bind = ipaddress.ip_address(env.get("WILDFIRE_HTTP_BIND", "127.0.0.1"))
    if not bind.is_loopback and bind not in TAILNET:
        raise ValueError(
            "WILDFIRE_HTTP_BIND must be loopback or a Tailscale IPv4 address"
        )
    origin = env.get("WILDFIRE_PUBLIC_ORIGIN", "http://127.0.0.1:8180")
    public = origin_scheme(origin) == "https"
    domain = env.get("WILDFIRE_DOMAIN", "")
    token = env.get("CLOUDFLARE_TUNNEL_TOKEN", "")
    if public or token or tailnet or not bind.is_loopback:
        password = env.get("POSTGRES_PASSWORD", DEMO_PASSWORD)
        if not re.fullmatch(r"[A-Za-z0-9._~-]{24,}", password) or is_placeholder(
            password
        ):
            raise ValueError(
                "Set POSTGRES_PASSWORD to at least 24 random URL-safe characters"
            )
    if domain and (not token or origin != "https://" + domain):
        raise ValueError(
            "Legacy WILDFIRE_DOMAIN must match the Cloudflare HTTPS origin with a token"
        )
    if token:
        if not public:
            raise ValueError("Cloudflare requires an HTTPS WILDFIRE_PUBLIC_ORIGIN")
        if (
            len(token) < 24
            or any(char.isspace() for char in token)
            or is_placeholder(token)
        ):
            raise ValueError(
                "Set CLOUDFLARE_TUNNEL_TOKEN to the token issued by Cloudflare"
            )
        profiles.append("public")
    elif public:
        if not gateway_setting and str(gateway) != DEFAULT_GATEWAY:
            raise ValueError(
                "Set WILDFIRE_COMPOSE_GATEWAY for Funnel on a custom subnet"
            )
        if not bind.is_loopback:
            raise ValueError("Funnel requires a loopback WILDFIRE_HTTP_BIND")
        funnel_port = env.get("WILDFIRE_FUNNEL_PORT", "8181")
        http_port = env.get("WILDFIRE_HTTP_PORT", "8180")
        if not all(
            re.fullmatch(r"[0-9]{1,5}", port) and 1 <= int(port) <= 65535
            for port in (funnel_port, http_port)
        ):
            raise ValueError(
                "WILDFIRE_FUNNEL_PORT and WILDFIRE_HTTP_PORT must be valid TCP ports"
            )
        if int(funnel_port) == int(http_port):
            raise ValueError("WILDFIRE_FUNNEL_PORT must differ from WILDFIRE_HTTP_PORT")
        profiles.append("funnel")
    return profiles


if __name__ == "__main__":
    try:
        print(" ".join(validate(dict(os.environ))))
    except ValueError as exc:
        raise SystemExit(str(exc)) from None
