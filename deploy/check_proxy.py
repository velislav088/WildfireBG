# SPDX-License-Identifier: GPL-3.0-or-later
"""Isolated-stack proxy regression: run from an untrusted IP, then the tunnel IP.

Never run against a live database: trusted mode submits 31 tiny runs to test budgets.
"""

import json
import os
import sys
import urllib.error
import urllib.request

import psycopg

trusted = sys.argv[1] == "trusted"
payload = json.dumps(
    {
        "landscape_id": "synthetic-01",
        "ignition": {"lat": 41.90787, "lon": 24.67873},
        "wind": {"speed_ms": 6, "toward_deg": 90},
        "ensemble_size": 1,
        "max_steps": 1,
    }
).encode()


def submit(ip: str) -> tuple[int, dict]:
    req = urllib.request.Request(
        "http://caddy/v1/runs",
        data=payload,
        headers={
            "Content-Type": "application/json",
            "CF-Connecting-IP": ip,
            "X-Forwarded-For": "203.0.113.254",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as response:
            return response.status, json.load(response)
    except urllib.error.HTTPError as exc:
        return exc.code, json.load(exc)


first = "198.51.100.1"
second = "198.51.100.2"
status, body = submit(first)
assert status == 202, body
with psycopg.connect(os.environ["WILDFIRE_DATABASE_URL"]) as conn:
    stored = conn.execute(
        "SELECT client_address FROM runs WHERE id = %s", (body["id"],)
    ).fetchone()[0]
stored = str(stored)
assert (stored == first) if trusted else (stored not in (first, "203.0.113.254")), (
    stored
)
if trusted:
    for _ in range(29):
        assert submit(first)[0] == 202
    status, body = submit(first)
    assert status == 429 and body["error"]["code"] == "rate_limited", body
    status, body = submit(second)
    assert status == 202, body
print(
    "trusted two-client budgets passed"
    if trusted
    else "untrusted spoofed headers rejected"
)
