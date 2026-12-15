# SPDX-License-Identifier: GPL-3.0-or-later
"""Offline regression checks for deployment input and data boundaries."""

import base64
import hashlib
import json
import re
import tempfile
import unittest
from pathlib import Path

from landscapes import verify
from validate import validate

PUBLIC_ORIGIN = "https://funnel.example.invalid"
PASSWORD = "example-only-nondefault_A7Yq92"
DEPLOY = Path(__file__).resolve().parent
# Site blocks start at the beginning of a line; "servers :80 {" in the options does not.
PLAIN_SITE = "\n:80 {"
FUNNEL_SITE = "\nhttp://:81 {"


def block(text: str, opener: str) -> str:
    """The body of the first `opener ... {` block, up to its matching brace."""
    start = text.index(opener) + len(opener)
    depth = 1
    for index in range(start, len(text)):
        depth += {"{": 1, "}": -1}.get(text[index], 0)
        if depth == 0:
            return text[start:index]
    raise ValueError(f"unclosed block {opener!r}")


def service(compose: str, name: str) -> str:
    """The lines of one Compose service, up to the next service or top-level key."""
    match = re.search(rf"(?ms)^  {re.escape(name)}:\n(.*?)(?=^  \S|^\S)", compose)
    assert match, name
    return match.group(1)


class SecurityConfigurationTests(unittest.TestCase):
    """Security headers, limits and container privileges (T-077, docs/security.md)."""

    caddyfile = (DEPLOY / "Caddyfile").read_text(encoding="utf-8")
    compose = (DEPLOY / "docker-compose.yml").read_text(encoding="utf-8")

    def test_web_policy_allows_exactly_the_inline_scripts_of_the_page(self) -> None:
        # The bytes the browser hashes: the text between <script> and </script>.
        html = (DEPLOY.parent / "web" / "index.html").read_bytes().decode("utf-8")
        bodies = re.findall(
            r"<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>", html, re.DOTALL
        )
        self.assertTrue(bodies)
        expected = {
            "'sha256-"
            + base64.b64encode(hashlib.sha256(body.encode()).digest()).decode()
            + "'"
            for body in bodies
        }
        policy = re.search(
            r'header @web Content-Security-Policy "([^"]+)"', self.caddyfile
        ).group(1)
        script_src = next(
            part.split()[1:]
            for part in policy.split(";")
            if part.split()[:1] == ["script-src"]
        )
        self.assertEqual({v for v in script_src if v.startswith("'sha256-")}, expected)
        for keyword in ("'unsafe-inline'", "'unsafe-eval'"):
            self.assertNotIn(keyword, policy)
        for directive in ("frame-ancestors 'none'", "object-src 'none'"):
            self.assertIn(directive, policy)

    def test_every_response_gets_the_security_headers(self) -> None:
        snippet = block(self.caddyfile, "(security_headers) {")
        headers = block(snippet, "header {")
        for line in (
            "X-Content-Type-Options nosniff",
            "X-Frame-Options DENY",
            "Referrer-Policy strict-origin-when-cross-origin",
            "Cross-Origin-Opener-Policy same-origin",
            "Permissions-Policy ",
        ):
            self.assertIn(line, headers)
        # A deletion inside the block would defer all of it, and error responses would
        # go out without these headers.
        self.assertNotRegex(headers, r"(?m)^\s*-|\bdefer\b")
        self.assertIn("header -Server", snippet)
        app = block(self.caddyfile, "(app) {")
        self.assertIn("import security_headers", app)
        for site in (PLAIN_SITE, FUNNEL_SITE):
            self.assertIn("import app", block(self.caddyfile, site))
        for matcher in ("@api_data", "@api_docs", "@web"):
            self.assertRegex(
                app,
                rf"header {matcher} Content-Security-Policy \"[^\"]*"
                r"frame-ancestors 'none'",
            )

    def test_hsts_only_on_the_https_funnel_listener(self) -> None:
        funnel = block(self.caddyfile, FUNNEL_SITE)
        self.assertIn('header Strict-Transport-Security "max-age=31536000"', funnel)
        self.assertNotIn("Strict-Transport-Security", block(self.caddyfile, PLAIN_SITE))
        self.assertEqual(self.caddyfile.count("Strict-Transport-Security"), 1)
        # Anything that did not come through the host's Funnel publish is refused first.
        self.assertLess(
            funnel.index("respond @outside_funnel 403"), funnel.index("import app")
        )

    def test_client_address_comes_only_from_the_trusted_hop(self) -> None:
        options = block(self.caddyfile, "{")
        funnel = block(options, "servers {$WILDFIRE_FUNNEL_LISTEN:127.0.0.1}:81 {")
        self.assertRegex(
            funnel, r"trusted_proxies static \{\$WILDFIRE_COMPOSE_GATEWAY:[\d.]+\}/32\n"
        )
        self.assertIn("trusted_proxies_strict", funnel)
        self.assertIn("client_ip_headers X-Forwarded-For", funnel)
        tunnel = block(options, "servers :80 {")
        self.assertRegex(
            tunnel, r"trusted_proxies static \{\$WILDFIRE_TUNNEL_ADDRESS:[\d.]+\}/32\n"
        )
        self.assertIn("client_ip_headers CF-Connecting-IP", tunnel)
        # The API trusts only Caddy, and Caddy replaces whatever the client sent.
        self.assertIn("header_up X-Forwarded-For {client_ip}", self.caddyfile)
        self.assertIn(
            "WILDFIRE_TRUSTED_PROXIES: ${WILDFIRE_CADDY_ADDRESS:-172.30.84.2}/32",
            self.compose,
        )

    def test_body_size_and_slow_clients_are_bounded(self) -> None:
        self.assertRegex(
            block(self.caddyfile, "(app) {"), r"request_body \{\s+max_size 1MB\s+\}"
        )
        options = block(self.caddyfile, "{")
        for server in (
            "servers :80 {",
            "servers {$WILDFIRE_FUNNEL_LISTEN:127.0.0.1}:81 {",
        ):
            timeouts = block(block(options, server), "timeouts {")
            self.assertIn("read_header 10s", timeouts)
            self.assertIn("read_body 30s", timeouts)
        transport = block(self.caddyfile, "transport http {")
        self.assertIn("dial_timeout 5s", transport)
        self.assertIn("response_header_timeout 30s", transport)

    def test_containers_run_without_privileges(self) -> None:
        anchor = self.compose[
            self.compose.index("x-api: &api") : self.compose.index("\nservices:")
        ]
        self.assertIn("cap_drop: [ALL]", anchor)
        self.assertIn("'no-new-privileges:true'", anchor)
        for name in ("api", "worker-cpu", "migrate", "landscapes", "config-check"):
            self.assertIn("<<: *api", service(self.compose, name))
        for name in ("api", "worker-cpu"):
            definition = service(self.compose, name)
            self.assertIn("read_only: true", definition)
            self.assertNotIn("user:", definition)
        self.assertIn(
            "cap_add: [CHOWN, DAC_OVERRIDE, FOWNER]",
            service(self.compose, "landscapes"),
        )
        caddy = service(self.compose, "caddy")
        for line in (
            "cap_drop: [ALL]",
            "cap_add: [NET_BIND_SERVICE]",
            "'no-new-privileges:true'",
            "read_only: true",
        ):
            self.assertIn(line, caddy)
        self.assertNotIn("privileged", self.compose)
        self.assertNotIn("docker.sock", self.compose)
        dockerfile = (DEPLOY / "Dockerfile.api").read_text(encoding="utf-8")
        self.assertRegex(dockerfile, r"(?m)^USER wildfire$")

    def test_limits_have_safe_defaults_and_can_be_raised_without_editing(self) -> None:
        for line in (
            "WILDFIRE_RATE_LIMIT_PER_HOUR: ${WILDFIRE_RATE_LIMIT_PER_HOUR:-30}",
            "WILDFIRE_REQUEST_LIMIT_PER_MINUTE: ${WILDFIRE_REQUEST_LIMIT_PER_MINUTE:-1800}",
            "WILDFIRE_MAX_QUEUED_RUNS: ${WILDFIRE_MAX_QUEUED_RUNS:-100}",
            "WILDFIRE_QUEUED_DEADLINE_S: ${WILDFIRE_QUEUED_DEADLINE_S:-1800}",
            "WILDFIRE_MAX_REQUEST_BODY_BYTES: 65536",
            "WILDFIRE_CLIENT_ADDRESS_RETENTION_HOURS: 24",
        ):
            self.assertIn(line, self.compose)

    def test_cpu_worker_timeout_covers_the_cpu_step_cap(self) -> None:
        # 1,000 steps at 30 m/s take about 215 s on the CPU (docs/runbook.md).
        self.assertIn("WILDFIRE_ENGINE_TIMEOUT_S: 240", self.compose)


class DeploymentTests(unittest.TestCase):
    def test_api_proxy_routes_public_documentation(self) -> None:
        caddyfile = Path(__file__).with_name("Caddyfile").read_text(encoding="utf-8")
        self.assertIn(
            "@api path /v1/* /openapi.json /docs /redoc /docs/oauth2-redirect\n",
            caddyfile,
        )
        self.assertRegex(caddyfile, r"handle @api \{\s+reverse_proxy api:8000 \{")

    def test_proxy_addresses_must_be_outside_dynamic_pool(self):
        for values in (
            {"WILDFIRE_CADDY_ADDRESS": "172.30.84.140"},
            {"WILDFIRE_TUNNEL_ADDRESS": "172.30.85.3"},
            {"WILDFIRE_COMPOSE_DYNAMIC_RANGE": "172.30.85.128/25"},
            {"WILDFIRE_CADDY_ADDRESS": "172.30.84.3"},
        ):
            with self.subTest(values=values), self.assertRaises(ValueError):
                validate(values)

    def test_empty_configuration_is_private(self):
        self.assertEqual(validate({}), [])

    def test_https_origin_selects_funnel_without_token(self):
        self.assertEqual(
            validate(
                {"WILDFIRE_PUBLIC_ORIGIN": PUBLIC_ORIGIN, "POSTGRES_PASSWORD": PASSWORD}
            ),
            ["funnel"],
        )

    def test_https_origin_rejects_placeholder_password_for_either_bind(self):
        for bind in ("127.0.0.1", "100.64.0.10"):
            for password in (
                "local-only-change-me",
                "change-me-to-a-random-password",
                "YOUR_POSTGRES_PASSWORD_HERE",
                "x" * 24,
            ):
                with (
                    self.subTest(bind=bind, password=password),
                    self.assertRaisesRegex(ValueError, "POSTGRES_PASSWORD"),
                ):
                    validate(
                        {
                            "WILDFIRE_HTTP_BIND": bind,
                            "WILDFIRE_PUBLIC_ORIGIN": PUBLIC_ORIGIN,
                            "POSTGRES_PASSWORD": password,
                        }
                    )

    def test_funnel_requires_loopback_web_bind_and_distinct_ports(self):
        for overrides in (
            {"WILDFIRE_HTTP_BIND": "100.64.0.10"},
            {"WILDFIRE_FUNNEL_PORT": "8180"},
            {"WILDFIRE_FUNNEL_PORT": "65536"},
        ):
            with self.subTest(overrides=overrides), self.assertRaises(ValueError):
                validate(
                    {
                        "WILDFIRE_PUBLIC_ORIGIN": PUBLIC_ORIGIN,
                        "POSTGRES_PASSWORD": PASSWORD,
                        **overrides,
                    }
                )

    def test_public_origin_cannot_contain_credentials_or_a_path(self):
        for origin in (
            "https://",
            "https://user@funnel.example.invalid",
            PUBLIC_ORIGIN + "/map",
        ):
            with (
                self.subTest(origin=origin),
                self.assertRaisesRegex(ValueError, "WILDFIRE_PUBLIC_ORIGIN"),
            ):
                validate(
                    {"WILDFIRE_PUBLIC_ORIGIN": origin, "POSTGRES_PASSWORD": PASSWORD}
                )

    def test_funnel_trust_uses_usable_gateway_outside_dynamic_pool(self):
        config = {
            "WILDFIRE_COMPOSE_SUBNET": "172.30.85.0/24",
            "WILDFIRE_COMPOSE_DYNAMIC_RANGE": "172.30.85.128/25",
            "WILDFIRE_CADDY_ADDRESS": "172.30.85.2",
            "WILDFIRE_TUNNEL_ADDRESS": "172.30.85.3",
            "WILDFIRE_PUBLIC_ORIGIN": PUBLIC_ORIGIN,
            "POSTGRES_PASSWORD": PASSWORD,
        }
        for gateway in ("172.30.84.1", "172.30.85.2", "172.30.85.140"):
            with self.subTest(gateway=gateway), self.assertRaises(ValueError):
                validate({**config, "WILDFIRE_COMPOSE_GATEWAY": gateway})
        self.assertEqual(
            validate({**config, "WILDFIRE_COMPOSE_GATEWAY": "172.30.85.1"}), ["funnel"]
        )
        with self.assertRaisesRegex(ValueError, "WILDFIRE_COMPOSE_GATEWAY"):
            validate(config)
        self.assertEqual(
            validate(
                {
                    **config,
                    "WILDFIRE_COMPOSE_GATEWAY": "172.30.85.1",
                    "CLOUDFLARE_TUNNEL_TOKEN": "dGhpcy1pcy1hLXRlc3QtZml4dHVyZQ==",
                }
            ),
            ["public"],
        )

    def test_custom_subnet_needs_its_own_gateway_in_every_mode(self):
        # Compose pins the bridge gateway; the default only fits the default subnet.
        config = {
            "WILDFIRE_COMPOSE_SUBNET": "172.30.85.0/24",
            "WILDFIRE_COMPOSE_DYNAMIC_RANGE": "172.30.85.128/25",
            "WILDFIRE_CADDY_ADDRESS": "172.30.85.2",
            "WILDFIRE_TUNNEL_ADDRESS": "172.30.85.3",
        }
        with self.assertRaisesRegex(ValueError, "WILDFIRE_COMPOSE_GATEWAY"):
            validate(config)
        self.assertEqual(
            validate({**config, "WILDFIRE_COMPOSE_GATEWAY": "172.30.85.1"}), []
        )

    def test_reject_public_and_loopback_tailnet_database_bindings(self):
        for address in ("0.0.0.0", "::", "", "192.168.1.2", "127.0.0.1"):
            if address:
                with self.subTest(address=address), self.assertRaises(ValueError):
                    validate({"WILDFIRE_TAILNET_IP": address})

    def test_tailnet_binding_enables_only_database_override(self):
        self.assertEqual(
            validate(
                {"WILDFIRE_TAILNET_IP": "100.64.0.10", "POSTGRES_PASSWORD": PASSWORD}
            ),
            ["tailnet"],
        )

    def test_cloudflare_token_selects_public_profile_with_https_origin(self):
        token = "dGhpcy1pcy1hLXRlc3QtZml4dHVyZQ=="
        for env in (
            {"CLOUDFLARE_TUNNEL_TOKEN": token},
            {"WILDFIRE_DOMAIN": "cloudflare.example.invalid"},
            {
                "WILDFIRE_DOMAIN": "cloudflare.example.invalid",
                "CLOUDFLARE_TUNNEL_TOKEN": token,
            },
            {
                "CLOUDFLARE_TUNNEL_TOKEN": "replace-with-your-tunnel-token",
                "WILDFIRE_PUBLIC_ORIGIN": PUBLIC_ORIGIN,
            },
        ):
            with self.subTest(keys=list(env)), self.assertRaises(ValueError):
                validate({"POSTGRES_PASSWORD": PASSWORD, **env})
        for domain in ({}, {"WILDFIRE_DOMAIN": "cloudflare.example.invalid"}):
            self.assertEqual(
                validate(
                    {
                        **domain,
                        "CLOUDFLARE_TUNNEL_TOKEN": token,
                        "WILDFIRE_PUBLIC_ORIGIN": "https://cloudflare.example.invalid",
                        "POSTGRES_PASSWORD": PASSWORD,
                    }
                ),
                ["public"],
            )

    def test_never_publish_web_on_unspecified_or_lan_address(self):
        for address in ("0.0.0.0", "::", "192.168.1.2"):
            with self.subTest(address=address), self.assertRaises(ValueError):
                validate({"WILDFIRE_HTTP_BIND": address})

    def test_verified_manifest_remains_authoritative(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "fuel.tif").write_bytes(b"fuel")
            (root / "elevation.tif").write_bytes(b"elevation")
            pin = root / "pin.json"
            original = json.dumps(
                {
                    "checksums": {
                        name: hashlib.sha256((root / name).read_bytes()).hexdigest()
                        for name in ("fuel.tif", "elevation.tif")
                    }
                }
            )
            pin.write_text(original)
            verify(root, pin)
            (root / "fuel.tif").write_bytes(b"different")
            with self.assertRaisesRegex(ValueError, "checksum"):
                verify(root, pin)
            self.assertEqual(pin.read_text(), original)


if __name__ == "__main__":
    unittest.main()
