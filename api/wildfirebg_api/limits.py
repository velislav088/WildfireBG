# SPDX-License-Identifier: GPL-3.0-or-later
import math
import time
from collections.abc import Callable
from ipaddress import ip_address, ip_network

from fastapi import Request
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from .models import ApiError, ErrorCode, ErrorResponse

# An IPv6 client is normally given a whole /64; counting each address separately would let it
# rotate addresses inside its own network to bypass every per-client limit.
IPV6_CLIENT_PREFIX = 64


def rate_key(address: str) -> str:
    """Return the key that per-client limits count by, and that a run stores.

    An IPv4 address is its own key. An IPv6 address counts as its /64 network, written as the
    network (``2001:db8::/64``), and an IPv4-mapped IPv6 address counts as the IPv4 address.
    A value that is not an address (``unknown``) is kept as given.
    """
    try:
        parsed = ip_address(address)
    except ValueError:
        return address
    if parsed.version == 6:
        if parsed.ipv4_mapped is not None:
            return str(parsed.ipv4_mapped)
        return str(ip_network((parsed, IPV6_CLIENT_PREFIX), strict=False))
    return str(parsed)


def client_address(request: Request, trusted_proxies: list[str]) -> str:
    peer = request.client.host if request.client else "unknown"
    networks = [ip_network(item) for item in trusted_proxies]
    try:
        address = ip_address(peer)
        if not any(address in network for network in networks):
            return str(address)
        # Walk from the socket peer towards the first untrusted hop. Never trust
        # a caller-supplied leftmost address past that boundary.
        forwarded = request.headers.get("x-forwarded-for", "").split(",")
        for hop in reversed(forwarded):
            if not any(address in network for network in networks):
                break
            address = ip_address(hop.strip())
        return str(address)
    except ValueError:
        return peer


class RequestRateLimitMiddleware:
    """Per-client request budget for every HTTP request, kept in this process's memory.

    A token bucket per rate key: a client may send ``per_minute`` requests a minute on average,
    in bursts of up to a sixth of that. Above it the API answers ``429 rate_limited`` with
    ``Retry-After`` before any handler, body read or database call, so a rejected request costs
    almost nothing. ``per_minute`` 0 turns the budget off. The default is far above what a group
    of people sharing one address does with the web app; it stops one source from flooding the
    API. At most ``max_clients`` buckets are kept: when the table is full, refilled (idle)
    buckets are dropped, and a new client that still finds no room is let through.
    """

    def __init__(
        self,
        app: ASGIApp,
        per_minute: int,
        trusted_proxies: list[str],
        max_clients: int = 50_000,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.app = app
        self.rate = per_minute / 60
        self.burst = max(1.0, per_minute / 6)
        self.trusted_proxies = trusted_proxies
        self.max_clients = max_clients
        self.clock = clock
        self.buckets: dict[str, tuple[float, float]] = {}

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or self.rate <= 0:
            await self.app(scope, receive, send)
            return
        key = rate_key(client_address(Request(scope), self.trusted_proxies))
        wait = self.take(key)
        if wait is None:
            await self.app(scope, receive, send)
            return
        response = JSONResponse(
            status_code=429,
            content=ErrorResponse(
                error=ApiError(code=ErrorCode.rate_limited, message="Request limit reached")
            ).model_dump(mode="json"),
            headers={"Retry-After": str(wait)},
        )
        await response(scope, receive, send)

    def take(self, key: str) -> int | None:
        """Spend one token of ``key``. None when allowed, else the seconds until one is back."""
        now = self.clock()
        tokens, last = self.buckets.get(key, (self.burst, now))
        tokens = min(self.burst, tokens + (now - last) * self.rate)
        if tokens >= 1:
            if key not in self.buckets and len(self.buckets) >= self.max_clients:
                self._prune(now)
                if len(self.buckets) >= self.max_clients:
                    return None
            self.buckets[key] = (tokens - 1, now)
            return None
        self.buckets[key] = (tokens, now)
        return max(1, math.ceil((1 - tokens) / self.rate))

    def _prune(self, now: float) -> None:
        idle = [
            key
            for key, (tokens, last) in self.buckets.items()
            if tokens + (now - last) * self.rate >= self.burst
        ]
        for key in idle:
            del self.buckets[key]


class BodyLimitMiddleware:
    def __init__(self, app: ASGIApp, max_bytes: int) -> None:
        self.app = app
        self.max_bytes = max_bytes

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        body = bytearray()
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            chunk = message.get("body", b"")
            if len(body) + len(chunk) > self.max_bytes:
                response = JSONResponse(
                    status_code=422,
                    content=ErrorResponse(
                        error=ApiError(
                            code=ErrorCode.limit_exceeded, message="Request body limit exceeded"
                        )
                    ).model_dump(mode="json"),
                )
                await response(scope, receive, send)
                return
            body.extend(chunk)
            if not message.get("more_body", False):
                break

        delivered = False

        async def replay() -> Message:
            nonlocal delivered
            if delivered:
                return await receive()
            delivered = True
            return {"type": "http.request", "body": bytes(body), "more_body": False}

        await self.app(scope, replay, send)
