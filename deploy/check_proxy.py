# SPDX-License-Identifier: GPL-3.0-or-later
"""Exercise the proxy trust boundaries from the corresponding network peers.

Run only on a disposable stack: each trusted check submits 31 tiny runs.
"""

import argparse
import json
import os
import urllib.error
import urllib.request

import psycopg

payload = json.dumps(
    {
        "landscape_id": "synthetic-01",
        "ignition": {"lat": 41.90787, "lon": 24.67873},
        "wind": {"speed_ms": 6, "toward_deg": 90},
        "ensemble_size": 1,
        "max_steps": 1,
    }
).encode()


def submit(origin: str, cf_ip: str, forwarded_for: str) -> tuple[int, dict]:
    req = urllib.request.Request(
        origin + "/v1/runs",
        data=payload,
        headers={
            "Content-Type": "application/json",
            "CF-Connecting-IP": cf_ip,
            "X-Forwarded-For": forwarded_for,
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as response:
            return response.status, json.load(response)
    except urllib.error.HTTPError as exc:
        if exc.headers.get_content_type() == "application/json":
            return exc.code, json.load(exc)
        return exc.code, {}


def stored_address(run_id: str) -> str:
    with psycopg.connect(os.environ["WILDFIRE_DATABASE_URL"]) as conn:
        row = conn.execute(
            "SELECT client_address FROM runs WHERE id = %s", (run_id,)
        ).fetchone()
    assert row is not None, run_id
    return str(row[0])


def check_untrusted(main_origin: str, funnel_origin: str | None) -> None:
    forged_cf = "203.0.113.253"
    forged_xff = "203.0.113.254"
    status, body = submit(main_origin, forged_cf, forged_xff)
    assert status == 202, (status, body)
    stored = stored_address(body["id"])
    assert stored not in (forged_cf, forged_xff), stored
    if funnel_origin:
        status, body = submit(funnel_origin, forged_cf, forged_xff)
        assert status == 403, (status, body)


def check_budget(mode: str, origin: str) -> None:
    first, second = (
        ("198.51.100.1", "198.51.100.2")
        if mode == "cloudflare"
        else ("198.51.100.3", "2001:db8::4")
    )
    # The budget of an IPv6 client is kept for its whole /64 network, the block one home or
    # phone receives, so that is what the run records (docs/security.md, T-077).
    second_key = "2001:db8::/64" if second == "2001:db8::4" else second

    def submit_as(client: str, number: int) -> tuple[int, dict]:
        forged = f"203.0.113.{number + 1}"
        if mode == "cloudflare":
            return submit(origin, client, forged)
        # Funnel sets a single XFF value. Also exercise right-to-left handling if a
        # proxy appended the verified value to a caller-supplied prefix.
        forwarded_for = client if number == 0 else f"{forged}, {client}"
        return submit(origin, forged, forwarded_for)

    for index in range(30):
        status, body = submit_as(first, index)
        assert status == 202, (status, body)
        assert stored_address(body["id"]) == first, body
    status, body = submit_as(first, 30)
    assert status == 429 and body["error"]["code"] == "rate_limited", body
    status, body = submit_as(second, 0)
    assert status == 202, (status, body)
    assert stored_address(body["id"]) == second_key, body


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("untrusted", "cloudflare", "funnel"))
    parser.add_argument("origin")
    parser.add_argument("--untrusted-funnel-origin")
    args = parser.parse_args()
    if args.mode == "untrusted":
        check_untrusted(args.origin, args.untrusted_funnel_origin)
    else:
        check_budget(args.mode, args.origin)
    print(f"{args.mode} proxy check passed")
