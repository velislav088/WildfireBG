# SPDX-License-Identifier: GPL-3.0-or-later
"""Offline regression checks for deployment input and data boundaries."""

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from landscapes import verify
from validate import validate


class DeploymentTests(unittest.TestCase):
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

    def test_reject_public_and_loopback_tailnet_database_bindings(self):
        for address in ("0.0.0.0", "::", "", "192.168.1.2", "127.0.0.1"):
            if address:
                with self.subTest(address=address), self.assertRaises(ValueError):
                    validate({"WILDFIRE_TAILNET_IP": address})

    def test_tailnet_binding_enables_only_database_override(self):
        self.assertEqual(
            validate(
                {"WILDFIRE_TAILNET_IP": "100.64.0.10", "POSTGRES_PASSWORD": "a" * 40}
            ),
            ["tailnet"],
        )

    def test_tunnel_needs_domain_origin_and_nondefault_password(self):
        for env in (
            {"CLOUDFLARE_TUNNEL_TOKEN": "test"},
            {"WILDFIRE_DOMAIN": "example.org"},
            {"WILDFIRE_DOMAIN": "example.org", "CLOUDFLARE_TUNNEL_TOKEN": "test"},
        ):
            with self.subTest(keys=list(env)), self.assertRaises(ValueError):
                validate(env)
        self.assertEqual(
            validate(
                {
                    "WILDFIRE_DOMAIN": "example.org",
                    "CLOUDFLARE_TUNNEL_TOKEN": "test",
                    "WILDFIRE_PUBLIC_ORIGIN": "https://example.org",
                    "POSTGRES_PASSWORD": "a" * 40,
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
