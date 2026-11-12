#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Check the real demo using Python 3.12's standard library only.

Every invocation consumes the normal client rate budget (30 submissions/hour).
The uptime watch runs twice/hour. Do not retry a failed submission automatically.
No credentials, response error bodies or full URLs are printed or saved.
"""

import argparse
import http.client
import json
import queue
import re
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from uuid import uuid4


class SmokeError(Exception):
    """Sanitized diagnostic suitable for public workflow logs."""


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class RootParser(HTMLParser):
    found = False

    def handle_starttag(self, tag, attrs):
        if dict(attrs).get("id") == "root":
            self.found = True


def validate_url(value: str) -> str:
    try:
        url = urllib.parse.urlsplit(value)
        if (
            url.scheme not in ("http", "https")
            or not url.hostname
            or url.username
            or url.password
            or url.query
            or url.fragment
        ):
            raise ValueError
        _ = url.port
    except ValueError:
        raise SmokeError(
            "base URL must be HTTP(S), without credentials, query or fragment"
        ) from None
    return value.rstrip("/")


def smoke(
    base_url: str,
    web_url: str | None = None,
    *,
    run_timeout: float = 120,
    poll_interval: float = 1,
) -> None:
    base = validate_url(base_url)
    web = validate_url(web_url) if web_url else base
    opener = urllib.request.build_opener(NoRedirect)
    step = "health"

    def fetch(
        url: str,
        *,
        body: dict | None = None,
        timeout: float = 15,
        expected: int = 200,
        limit: int = 1048576,
    ) -> bytes:
        headers = {"Accept": "application/json", "User-Agent": "WildfireBG-smoke/1"}
        data = None
        if body is not None:
            data = json.dumps(body).encode()
            headers.update(
                {"Content-Type": "application/json", "Idempotency-Key": str(uuid4())}
            )
        request = urllib.request.Request(url, data=data, headers=headers)

        def read_response() -> bytes:
            try:
                with opener.open(request, timeout=max(0.001, timeout)) as response:
                    if response.status != expected:
                        raise SmokeError(f"{step}: unexpected HTTP status")
                    content = response.read(limit + 1)
                    if len(content) > limit:
                        raise SmokeError(f"{step}: response too large")
                    return content
            except urllib.error.HTTPError as exc:
                exc.close()
                raise SmokeError(f"{step}: HTTP {exc.code}") from None
            except (OSError, ValueError, http.client.HTTPException):
                raise SmokeError(f"{step}: network or response failure") from None

        result: queue.Queue[bytes | SmokeError] = queue.Queue(maxsize=1)

        def receive() -> None:
            try:
                result.put(read_response())
            except SmokeError as exc:
                result.put(exc)

        # Socket timeouts limit inactivity, not elapsed time. Bound DNS/open/read together.
        # Failure exits this one-shot CLI; a blocked daemon cannot prolong shutdown or
        # emit an upstream exception. No further submission is made after a timeout.
        threading.Thread(target=receive, daemon=True).start()
        try:
            outcome = result.get(timeout=max(0.001, timeout))
        except queue.Empty:
            raise SmokeError(f"{step}: request deadline exceeded") from None
        if isinstance(outcome, SmokeError):
            raise outcome
        return outcome

    def document(url: str, **options) -> dict:
        try:
            result = json.loads(fetch(url, **options))
            if not isinstance(result, dict):
                raise SmokeError(f"{step}: invalid JSON response")
            return result
        except (ValueError, UnicodeError):
            raise SmokeError(f"{step}: invalid JSON response") from None

    if document(base + "/v1/health").get("status") != "ok":
        raise SmokeError("health: dependency not healthy")
    print("OK health", flush=True)
    step = "landscapes"
    items = document(base + "/v1/landscapes").get("items")
    if not isinstance(items, list) or not {"synthetic-01", "kresna"}.issubset(
        {
            item.get("id")
            for item in items
            if isinstance(item, dict) and isinstance(item.get("id"), str)
        }
    ):
        raise SmokeError("landscapes: synthetic-01 or kresna missing")
    print("OK landscapes", flush=True)
    step = "run"
    deadline = time.monotonic() + run_timeout
    submission = document(
        base + "/v1/runs",
        expected=202,
        timeout=min(15, run_timeout),
        body={
            "landscape_id": "synthetic-01",
            "ignition": {"lat": 41.90787, "lon": 24.67873},
            "wind": {"speed_ms": 6, "toward_deg": 90},
            "ensemble_size": 50,
            "max_steps": 100,
        },
    )
    run_id = submission.get("id")
    if not isinstance(run_id, str) or not re.fullmatch(
        r"run_[A-Za-z0-9_-]{1,80}", run_id
    ):
        raise SmokeError("run: invalid submission response")
    path = base + "/v1/runs/" + run_id
    while True:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise SmokeError("run: deadline exceeded")
        state = document(path, timeout=min(15, remaining)).get("state")
        if time.monotonic() > deadline:
            raise SmokeError("run: deadline exceeded")
        if state == "succeeded":
            break
        if state in ("failed", "expired"):
            raise SmokeError("run: failed or expired")
        if state not in ("queued", "running"):
            raise SmokeError("run: unexpected state")
        time.sleep(min(poll_interval, max(0, deadline - time.monotonic())))
    print(f"OK run {run_id}", flush=True)
    step = "tiff"
    content = fetch(path + "/burn_probability.tif", limit=16777216)
    if len(content) <= 1024 or content[:4] not in (b"II*\x00", b"MM\x00*"):
        raise SmokeError("tiff: invalid signature or size")
    print("OK TIFF", flush=True)
    step = "web"
    parser = RootParser()
    try:
        parser.feed(fetch(web + "/").decode("utf-8"))
    except (ValueError, UnicodeError):
        raise SmokeError("web: invalid HTML") from None
    if not parser.found:
        raise SmokeError("web: application root missing")
    print("OK web", flush=True)


def main() -> int:
    parser = argparse.ArgumentParser(description="Check the demo end to end")
    parser.add_argument("base_url")
    parser.add_argument(
        "--web-url", help="Separate web origin for the native local stack"
    )
    args = parser.parse_args()
    try:
        smoke(args.base_url, args.web_url)
    except SmokeError as exc:
        print(f"FAIL {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
