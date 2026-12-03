# SPDX-License-Identifier: GPL-3.0-or-later
"""Check the security headers, caching and body limit of a running site (T-077).

Run against a local or CI stack only, never as a load test: it sends about ten requests.
    python3 deploy/check_headers.py http://127.0.0.1:8180
    python3 deploy/check_headers.py http://127.0.0.1:8181 --hsts
Standard library only, so it runs on any host with Python 3.10+. See docs/security.md.
"""

import argparse
import base64
import hashlib
import re
import urllib.error
import urllib.request

COMMON = {
    "x-content-type-options": "nosniff",
    "x-frame-options": "DENY",
    "referrer-policy": "strict-origin-when-cross-origin",
    "cross-origin-opener-policy": "same-origin",
}
HSTS = "max-age=31536000"


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


OPENER = urllib.request.build_opener(NoRedirect)


def fetch(url: str) -> tuple[int, dict[str, str], bytes]:
    request = urllib.request.Request(url)
    try:
        with OPENER.open(request, timeout=15) as response:
            return response.status, _lower(response.headers), response.read()
    except urllib.error.HTTPError as error:
        return error.code, _lower(error.headers), error.read()


def _lower(headers) -> dict[str, str]:
    return {key.lower(): value for key, value in headers.items()}


def directives(policy: str) -> dict[str, list[str]]:
    parsed: dict[str, list[str]] = {}
    for part in policy.split(";"):
        words = part.split()
        if words:
            parsed[words[0]] = words[1:]
    return parsed


def inline_script_hashes(html: str) -> set[str]:
    bodies = re.findall(r"<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>", html, re.DOTALL)
    return {
        "'sha256-"
        + base64.b64encode(hashlib.sha256(body.encode()).digest()).decode()
        + "'"
        for body in bodies
    }


def check_common(path: str, headers: dict[str, str], hsts: bool) -> None:
    for name, value in COMMON.items():
        assert headers.get(name) == value, (path, name, headers.get(name))
    assert "camera=()" in headers.get("permissions-policy", ""), (path, headers)
    # Neither Caddy nor the API names its software on a completed response.
    assert "server" not in headers, (
        path,
        "Server header is sent",
        headers.get("server"),
    )
    if hsts:
        assert headers.get("strict-transport-security") == HSTS, (path, headers)
    else:
        assert "strict-transport-security" not in headers, (path, "HSTS on plain HTTP")


def check_page(origin: str, path: str, hsts: bool) -> str:
    status, headers, body = fetch(origin + path)
    assert status == 200, (path, status)
    check_common(path, headers, hsts)
    assert headers.get("cache-control") == "no-cache", (
        path,
        headers.get("cache-control"),
    )
    policy = directives(headers.get("content-security-policy", ""))
    assert policy.get("default-src") == ["'self'"], (path, policy)
    assert policy.get("frame-ancestors") == ["'none'"], (path, policy)
    assert policy.get("object-src") == ["'none'"], (path, policy)
    for name in ("script-src", "style-src"):
        assert "'unsafe-inline'" not in policy.get(name, []), (path, name, policy)
        assert "'unsafe-eval'" not in policy.get(name, []), (path, name, policy)
    html = body.decode()
    missing = inline_script_hashes(html) - set(policy.get("script-src", []))
    assert not missing, (path, "inline script not allowed by the policy", missing)
    return html


def check(origin: str, hsts: bool) -> None:
    origin = origin.rstrip("/")
    html = check_page(origin, "/", hsts)
    check_page(origin, "/map", hsts)

    asset = re.search(r'src="(/assets/[^"]+\.js)"', html)
    assert asset, "the page loads no /assets/ script"
    status, headers, _ = fetch(origin + asset.group(1))
    assert status == 200, (asset.group(1), status)
    check_common(asset.group(1), headers, hsts)
    assert headers.get("cache-control") == "public, max-age=31536000, immutable", (
        headers
    )

    status, headers, _ = fetch(origin + "/v1/health")
    assert status in (200, 503), ("/v1/health", status)
    check_common("/v1/health", headers, hsts)
    policy = directives(headers.get("content-security-policy", ""))
    assert policy.get("default-src") == ["'none'"], ("/v1/health", policy)
    assert policy.get("frame-ancestors") == ["'none'"], ("/v1/health", policy)

    status, headers, _ = fetch(origin + "/docs")
    assert status == 200, ("/docs", status)
    check_common("/docs", headers, hsts)
    assert "frame-ancestors 'none'" in headers.get("content-security-policy", ""), (
        headers
    )

    status, headers, _ = fetch(origin + "/.vite/manifest.json")
    assert status == 404, ("/.vite/manifest.json", status)
    # An API error response carries the headers too.
    status, headers, _ = fetch(origin + "/v1/runs/run_00000000000000000000000000000000")
    assert status == 404, ("unknown run", status)
    check_common("unknown run", headers, hsts)
    # The 1 MB body limit is checked with curl in CI: curl stops sending when Caddy answers
    # early, while urllib would see the closed socket instead of the 413.


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("origin")
    parser.add_argument(
        "--hsts",
        action="store_true",
        help="the origin is the Funnel listener: expect HSTS",
    )
    args = parser.parse_args()
    check(args.origin, args.hsts)
    print(f"header check passed for {args.origin}")
