# SPDX-License-Identifier: GPL-3.0-or-later
"""Pure parts of the failover benchmark. No network: the HTTP opener is a fake."""

import argparse
import email.message
import io
import json
import sys
import unittest
import urllib.error
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import failover  # noqa: E402


class Response(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def http_error(code, retry_after=None):
    headers = email.message.Message()
    if retry_after is not None:
        headers["Retry-After"] = retry_after
    return urllib.error.HTTPError("http://x/v1/runs", code, "x", headers, io.BytesIO(b"{}"))


class Maths(unittest.TestCase):
    def test_summary(self):
        s = failover.summarize([4.0, 1.0, 3.0, 2.0])
        self.assertEqual((s["n"], s["min"], s["median"], s["max"]), (4, 1.0, 2.5, 4.0))
        self.assertEqual(s["mean"], 2.5)
        self.assertEqual(s["p95"], 4.0)

    def test_summary_empty_and_single(self):
        self.assertEqual(failover.summarize([])["median"], None)
        self.assertEqual(failover.summarize([7.0])["p95"], 7.0)

    def test_p95_nearest_rank(self):
        self.assertEqual(failover.summarize([float(i) for i in range(1, 21)])["p95"], 19.0)

    def test_time_maths(self):
        self.assertEqual(failover.ms_to_s(1500), 1.5)
        self.assertIsNone(failover.ms_to_s(None))
        self.assertEqual(failover.throughput(10, 120.0), 5.0)
        self.assertEqual(failover.throughput(10, 0), 0.0)

    def test_timings_from_run(self):
        run = {"queue_wait_ms": 2000, "run_duration_ms": 500, "total_duration_ms": None}
        self.assertEqual(
            failover.run_timings(run),
            {"queue_wait_s": 2.0, "run_duration_s": 0.5, "total_s": None},
        )

    def test_retry_after(self):
        self.assertEqual(failover.parse_retry_after("7"), 7.0)
        self.assertEqual(failover.parse_retry_after(None, 5), 5)
        self.assertEqual(failover.parse_retry_after("soon", 5), 5)
        self.assertEqual(failover.parse_retry_after("-3", 5), 5)

    def test_load_summary_groups_by_device(self):
        records = [
            {"ok": True, "device": "cpu", "compute_s": 2.0, "total_s": 5.0},
            {"ok": True, "device": "cuda:x", "compute_s": 1.0, "total_s": 2.0},
            {"ok": False, "error": "x"},
        ]
        summary = failover.summarize_load(records)
        self.assertEqual(summary["all"]["runs"], 2)
        self.assertEqual(summary["cpu"]["compute_s"]["median"], 2.0)
        self.assertEqual(summary["cuda:x"]["total_s"]["max"], 2.0)


class Parsing(unittest.TestCase):
    def test_defaults(self):
        args = failover.build_parser().parse_args(["load"])
        self.assertEqual((args.runs, args.concurrency, args.landscape), (20, 4, "kresna"))

    def test_victim(self):
        args = failover.build_parser().parse_args(
            ["takeover", "--victim", "A b::stop it::start it", "--repeat", "3"]
        )
        self.assertEqual(args.victim, [("A b", "stop it", "start it")])
        self.assertEqual(args.repeat, 3)

    def test_bad_victim_and_values(self):
        with self.assertRaises(argparse.ArgumentTypeError):
            failover.parse_victim("only-a-name")
        with self.assertRaises(argparse.ArgumentTypeError):
            failover.positive(int)("0")

    def test_body(self):
        body = failover.run_body("kresna", 300, 500)
        self.assertEqual((body["ensemble_size"], body["max_steps"]), (300, 500))
        self.assertEqual(body["landscape_id"], "kresna")


class Classify(unittest.TestCase):
    def test_outcomes(self):
        ok = {"state": "succeeded", "worker": "B"}
        self.assertEqual(failover.classify_takeover("A", "A", ok), "ok")
        self.assertEqual(
            failover.classify_takeover("A", "A", {"state": "succeeded", "worker": "A"}),
            "finished_before_stop",
        )
        self.assertEqual(failover.classify_takeover("A", "A", {"state": "failed"}), "failed")
        self.assertEqual(failover.classify_takeover("", "CPU", ok), "claimed_by_other")
        self.assertEqual(failover.classify_takeover("", None, ok), "not_observed")

    def test_worker_online(self):
        listing = {
            "items": [
                {"name": "A", "state": "busy", "heartbeat_age_s": 3},
                {"name": "B", "state": "offline", "heartbeat_age_s": 90},
                {"name": "C", "state": "online", "heartbeat_age_s": 40},
            ]
        }
        self.assertTrue(failover.worker_online(listing, "A"))
        self.assertFalse(failover.worker_online(listing, "B"))
        self.assertFalse(failover.worker_online(listing, "C"))
        self.assertFalse(failover.worker_online(listing, "D"))


class Client(unittest.TestCase):
    def api(self, *steps, max_wait=120.0):
        calls, sleeps = [], []

        def opener(request, timeout):
            calls.append(request)
            step = steps[len(calls) - 1]
            if isinstance(step, Exception):
                raise step
            return Response(json.dumps(step).encode())

        return failover.Api("https://example.test/", opener=opener, sleep=sleeps.append,
                            max_retry_wait_s=max_wait), calls, sleeps

    def test_429_waits_then_retries_with_same_key(self):
        api, calls, sleeps = self.api(http_error(429, "5"), {"id": "run_1"})
        self.assertEqual(api.submit({"a": 1}), {"id": "run_1"})
        self.assertEqual(sleeps, [5.0])
        self.assertEqual(api.rate_limit_waits, 1)
        self.assertEqual(
            calls[0].get_header("Idempotency-key"), calls[1].get_header("Idempotency-key")
        )

    def test_429_with_long_retry_after_stops(self):
        api, calls, sleeps = self.api(http_error(429, "3600"))
        with self.assertRaises(failover.BenchError) as raised:
            api.submit({})
        self.assertIn("3600", str(raised.exception))
        self.assertEqual((len(calls), sleeps), (1, []))

    def test_other_errors_are_sanitized(self):
        api, _, _ = self.api(http_error(503))
        with self.assertRaises(failover.BenchError) as raised:
            api.run("run_1")
        self.assertEqual(str(raised.exception), "GET /v1/runs/run_1: HTTP 503")

    def test_rejects_credentials_in_url(self):
        with self.assertRaises(failover.BenchError):
            failover.Api("https://user:pw@example.test")


if __name__ == "__main__":
    unittest.main()
