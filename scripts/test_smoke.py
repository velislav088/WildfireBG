# SPDX-License-Identifier: GPL-3.0-or-later
"""Smoke failure paths use a real local HTTP server, without API/database/GPU."""

import contextlib
import io
import json
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from scripts.smoke import SmokeError, smoke


class SmokeTests(unittest.TestCase):
    def setUp(self):
        self.mode = "ok"
        self.paths = []
        self.keys = []
        test = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                test.assertEqual(body["ensemble_size"], 50)
                test.assertEqual(body["max_steps"], 100)
                test.assertNotIn("seed", body)
                test.keys.append(self.headers["Idempotency-Key"])
                self.do_GET()

            def do_GET(self):
                test.paths.append(self.path)
                if test.mode == "malformed" and self.path == "/v1/health":
                    self.wfile.write(b"secret upstream details\r\n")
                    return
                status = 200
                if self.path == "/v1/health":
                    body = b'{"status":"ok"}'
                    if test.mode == "health":
                        status, body = 503, b"secret upstream details"
                    elif test.mode == "json":
                        body = b"not json secret details"
                elif self.path == "/v1/landscapes":
                    body = json.dumps(
                        {
                            "items": [
                                {"id": name}
                                for name in (
                                    ["synthetic-01"]
                                    if test.mode == "landscape"
                                    else ["synthetic-01", "kresna"]
                                )
                            ]
                        }
                    ).encode()
                elif self.path == "/v1/runs":
                    status = 400 if test.mode == "submit" else 202
                    body = b'{"id":"run_test","links":{"self":"/v1/runs/run_test"}}'
                elif self.path == "/v1/runs/run_test":
                    state = {
                        "failed": "failed",
                        "expired": "expired",
                        "timeout": "running",
                    }.get(test.mode, "succeeded")
                    body = json.dumps({"state": state}).encode()
                elif self.path == "/v1/runs/run_test/burn_probability.tif":
                    body = b"II*\x00" + b"x" * 1200
                    if test.mode == "tiff":
                        body = b"not a TIFF" * 200
                    elif test.mode == "short":
                        body = b"II*\x00"
                else:
                    body = (
                        b'<html><div id="root"></div></html>'
                        if test.mode != "web"
                        else b"<html>maintenance</html>"
                    )
                self.send_response(status)
                self.end_headers()
                if test.mode == "drip" and self.path == "/v1/runs/run_test":
                    try:
                        for byte in body:
                            self.wfile.write(bytes([byte]))
                            self.wfile.flush()
                            time.sleep(0.05)
                    except OSError:
                        pass
                    return
                self.wfile.write(body)

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base = "http://127.0.0.1:" + str(self.server.server_port)

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()

    def test_success_order_and_fresh_idempotency_keys(self):
        with contextlib.redirect_stdout(io.StringIO()) as output:
            smoke(self.base)
            smoke(self.base)
        self.assertEqual(
            self.paths[:6],
            [
                "/v1/health",
                "/v1/landscapes",
                "/v1/runs",
                "/v1/runs/run_test",
                "/v1/runs/run_test/burn_probability.tif",
                "/",
            ],
        )
        self.assertTrue(all(self.keys))
        self.assertNotEqual(*self.keys)
        self.assertEqual(len(output.getvalue().splitlines()), 10)

    def test_malformed_http_never_exposes_upstream_status_text(self):
        self.mode = "malformed"
        with self.assertRaises(SmokeError) as caught:
            smoke(self.base)
        self.assertNotIn("secret", str(caught.exception))

    def test_dripping_response_obeys_wall_clock_run_deadline(self):
        self.mode = "drip"
        started = time.monotonic()
        with contextlib.redirect_stdout(io.StringIO()), self.assertRaises(SmokeError):
            smoke(self.base, run_timeout=0.08, poll_interval=0.005)
        self.assertLess(time.monotonic() - started, 0.4)

    def test_failures_stop_before_later_steps_and_hide_response_details(self):
        for mode, forbidden in (
            ("health", "/v1/landscapes"),
            ("json", "/v1/landscapes"),
            ("landscape", "/v1/runs"),
            ("submit", "/v1/runs/run_test"),
            ("failed", "/"),
            ("expired", "/"),
            ("timeout", "/"),
            ("tiff", "/"),
            ("short", "/"),
            ("web", "unused"),
        ):
            self.mode, self.paths = mode, []
            with (
                self.subTest(mode=mode),
                contextlib.redirect_stdout(io.StringIO()),
                self.assertRaises(SmokeError) as caught,
            ):
                smoke(self.base, run_timeout=0.05, poll_interval=0.005)
            self.assertNotIn("secret", str(caught.exception))
            self.assertNotIn(forbidden, self.paths)

    def test_rejects_credentials_and_non_http_urls_without_echoing_them(self):
        for url in (
            "https://user:password@example.org",
            "file:///secret",
            self.base + "?token=secret",
        ):
            with self.subTest(url=url), self.assertRaises(SmokeError) as caught:
                smoke(url)
            self.assertNotIn("password", str(caught.exception))
            self.assertNotIn("secret", str(caught.exception))


if __name__ == "__main__":
    unittest.main()
