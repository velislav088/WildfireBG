# SPDX-License-Identifier: GPL-3.0-or-later
"""Offline regression checks for deployment input and data boundaries."""

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from landscapes import verify
from validate import validate

PUBLIC_ORIGIN = "https://funnel.example.invalid"
PASSWORD = "example-only-nondefault_A7Yq92"


class DeploymentTests(unittest.TestCase):
    def test_api_proxy_routes_public_documentation(self) -> None:
        caddyfile = Path(__file__).with_name("Caddyfile").read_text(encoding="utf-8")
        self.assertIn("@api path /v1/* /openapi.json /docs /redoc /docs/oauth2-redirect\n", caddyfile)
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
