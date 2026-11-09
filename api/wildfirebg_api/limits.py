# SPDX-License-Identifier: GPL-3.0-or-later
from ipaddress import ip_address, ip_network

from fastapi import Request
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from .models import ApiError, ErrorCode, ErrorResponse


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
