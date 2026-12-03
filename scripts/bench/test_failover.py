# SPDX-License-Identifier: GPL-3.0-or-later
"""Pure parts of the failover benchmark. No network: the HTTP opener is a fake."""

import argparse
import email.message
import io
import json
import sys
import unittest
import urllib.error
from unittest import mock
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
    def setUp(self):
        self.on_sleep = None
        self.post_times = []

    def api(self, *steps, max_wait=120.0):
        calls, sleeps = [], []
        self.clock = FakeClock()

        def sleep(seconds):
            sleeps.append(seconds)
            self.clock.sleep(seconds)
            if self.on_sleep:
                self.on_sleep()

        def opener(request, timeout):
            self.post_times.append(self.clock.t)
            calls.append(request)
            step = steps[len(calls) - 1]
            if isinstance(step, Exception):
                raise step
            return Response(json.dumps(step).encode())

        api = failover.Api(
            "https://example.test/",
            opener=opener,
            sleep=sleep,
            clock=self.clock,
            max_retry_wait_s=max_wait,
        )
        return api, calls, sleeps

    def test_429_waits_then_retries_with_same_key(self):
        api, calls, sleeps = self.api(http_error(429, "5"), {"id": "run_1"})
        self.assertEqual(api.submit({"a": 1}), {"id": "run_1"})
        self.assertAlmostEqual(sum(sleeps), 5.0, delta=0.01)
        self.assertEqual(api.rate_limit_waits, 1)
        self.assertEqual(
            calls[0].get_header("Idempotency-key"), calls[1].get_header("Idempotency-key")
        )

    def test_extended_cooldown_is_honoured_during_a_sleeping_retry(self):
        api, calls, sleeps = self.api(http_error(429, "2"), {"id": "run_1"})
        extended = []

        def another_thread_extends_the_cooldown():
            if not extended:  # during the first sleep slice another thread gets a 10 s 429
                extended.append(True)
                with api._lock:
                    api._cooldown_until = max(api._cooldown_until, self.clock.t + 10)

        self.on_sleep = another_thread_extends_the_cooldown
        api.submit({})
        self.assertEqual(len(calls), 2)
        self.assertGreaterEqual(self.post_times[1], 10.0)  # not retried after 2 s

    def test_halt_during_a_sleeping_retry_sends_no_further_post(self):
        api, calls, sleeps = self.api(http_error(429, "5"), {"id": "run_1"})

        def another_thread_halts():
            api.halted = "stop: Retry-After 3600"

        self.on_sleep = another_thread_halts
        with self.assertRaises(failover.RateLimited):
            api.submit({})
        self.assertEqual(len(calls), 1)

    def test_long_retry_after_on_a_get_also_stops_submissions(self):
        api, calls, _ = self.api(http_error(429, "3600"))
        with self.assertRaises(failover.RateLimited):
            api.workers()
        self.assertIsNotNone(api.halted)
        with self.assertRaises(failover.RateLimited):
            api.submit({})
        self.assertEqual(len(calls), 1)  # the POST was never sent

    def test_gets_are_spaced_while_a_long_retry_after_is_active(self):
        empty = {"items": []}
        api, calls, _ = self.api(http_error(429, "3600"), empty, empty, empty)
        with self.assertRaises(failover.RateLimited):
            api.workers()
        for _ in range(3):
            api.workers()
        gaps = [b - a for a, b in zip(self.post_times, self.post_times[1:])]
        self.assertEqual(len(calls), 4)
        self.assertTrue(all(gap >= 10.0 - 1e-9 for gap in gaps), gaps)

    def test_short_retry_after_on_a_get_is_waited_out(self):
        api, calls, _ = self.api(http_error(429, "3"), {"items": []})
        api.workers()
        self.assertGreaterEqual(self.post_times[1], 3.0)

    def test_restore_keeps_polling_through_a_long_get_429(self):
        listings = [one_worker(ts(i)) for i in range(1, 12)]
        api, calls, _ = self.api(http_error(429, "3600"), *listings)
        result = failover.restore_worker(
            api,
            "A",
            "start A",
            60.0,
            ts(0),
            run=lambda command: (0, 0.1),
            sleep=self.clock.sleep,
            clock=self.clock,
        )
        self.assertIsNotNone(result)  # two distinct values seen despite the 429
        gaps = [b - a for a, b in zip(self.post_times, self.post_times[1:])]
        self.assertTrue(all(gap >= 10.0 - 1e-9 for gap in gaps), gaps)

    def test_429_with_long_retry_after_stops(self):
        api, calls, sleeps = self.api(http_error(429, "3600"))
        with self.assertRaises(failover.BenchError) as raised:
            api.submit({})
        self.assertIn("3600", str(raised.exception))
        self.assertEqual((len(calls), sleeps), (1, []))
        with self.assertRaises(failover.RateLimited):  # nothing more is sent
            api.submit({})
        self.assertEqual(len(calls), 1)

    def test_other_errors_are_sanitized(self):
        api, _, _ = self.api(http_error(503))
        with self.assertRaises(failover.BenchError) as raised:
            api.run("run_1")
        self.assertEqual(str(raised.exception), "GET /v1/runs/run_1: HTTP 503")

    def test_rejects_credentials_in_url(self):
        with self.assertRaises(failover.BenchError):
            failover.Api("https://user:pw@example.test")


LISTING_FRESH = {
    "items": [
        {
            "name": n,
            "state": "online",
            "heartbeat_age_s": 0.2,
            "last_seen_at": "2026-12-02T20:00:00Z",
        }
        for n in ("A", "B", "Homelab CPU")
    ]
}


class FakeClock:
    """Monotonic seconds; sleeping moves the clock."""

    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t

    def sleep(self, seconds):
        self.t += seconds


class FakeWorkers:
    """api.workers() for restore tests: ``listing`` is a function of the fake time."""

    def __init__(self, listing):
        self.listing = listing

    def workers(self):
        return self.listing()


def ts(n):
    """An API-style UTC timestamp n seconds into the test day."""
    return f"2026-12-02T20:{n // 60:02d}:{n % 60:02d}Z"


def one_worker(seen, state="online"):
    return {"items": [{"name": "A", "state": state, "heartbeat_age_s": 1.0, "last_seen_at": seen}]}


class Restore(unittest.TestCase):
    def restore(self, codes, listing, before=None, timeout=60.0):
        clock = FakeClock()
        calls = []

        def run(command):
            calls.append(command)
            return codes[min(len(calls), len(codes)) - 1], 0.1

        result = failover.restore_worker(
            FakeWorkers(lambda: listing(clock)),
            "A",
            "start A",
            timeout,
            before,
            run=run,
            sleep=clock.sleep,
            clock=clock,
        )
        return result, calls

    def test_stale_value_never_confirms_even_with_a_future_timestamp(self):
        result, calls = self.restore([0], lambda c: one_worker("2999-01-01T00:00:00Z"), ts(0))
        self.assertIsNone(result)
        self.assertEqual(len(calls), 3)  # restarted three times, then reported

    def test_value_equal_to_before_never_counts(self):
        def listing(clock):  # the old value, then one new value, then the old value again
            return one_worker(ts(10) if clock.t < 4 or clock.t > 8 else ts(11))

        result, _ = self.restore([0], listing, before=ts(10))
        self.assertIsNone(result)

    def test_cached_older_value_then_final_pre_stop_value_is_not_a_restore(self):
        # The case of the review: a heartbeat landed while stopping. The cache first shows an
        # older value, then the final pre-stop value. Neither is newer than the baseline
        # (the newest of the last reads), so a worker that never came back is not confirmed.
        def listing(clock):
            return one_worker(ts(9) if clock.t < 4 else ts(10))

        result, _ = self.restore([0], listing, before=ts(10))
        self.assertIsNone(result)

    def test_two_distinct_values_older_than_the_baseline_never_confirm(self):
        result, _ = self.restore([0], lambda c: one_worker(ts(1 + int(c.t) % 5)), before=ts(30))
        self.assertIsNone(result)

    def test_missing_or_invalid_baseline_never_confirms(self):
        for before in (None, "not a time", "2026-12-02T20:00:10"):  # the last has no zone
            result, calls = self.restore([0], lambda c: one_worker(ts(10 + int(c.t))), before)
            self.assertIsNone(result)
            self.assertEqual(len(calls), 3)  # still started

    def test_two_distinct_new_values_confirm(self):
        def listing(clock):
            return one_worker(ts(10) if clock.t < 4 else ts(11) if clock.t < 20 else ts(12))

        result, calls = self.restore([0], listing, before=ts(10))
        self.assertIsNotNone(result)
        self.assertEqual(len(calls), 1)

    def test_offline_values_are_ignored(self):
        def listing(clock):
            return one_worker(ts(20 + int(clock.t) % 30), state="offline")

        result, _ = self.restore([0], listing, before=ts(10))
        self.assertIsNone(result)

    def test_restart_fails_once_then_succeeds(self):
        result, calls = self.restore([1, 0], lambda c: one_worker(ts(20 + int(c.t))), ts(10))
        self.assertIsNotNone(result)
        self.assertEqual(calls, ["start A", "start A"])

    def test_restart_always_fails(self):
        result, calls = self.restore([1], lambda c: one_worker(ts(20 + int(c.t))), ts(10))
        self.assertIsNone(result)
        self.assertEqual(len(calls), 3)

    def test_baseline_is_the_newest_of_the_last_two_reads(self):
        reads = iter([one_worker(ts(5)), one_worker(ts(9))])
        api = FakeWorkers(lambda: next(reads))
        with mock.patch.object(failover.time, "sleep", lambda s: None):
            self.assertEqual(failover.read_baselines(api, ["A"]), {"A": ts(9)})

    def test_no_baseline_means_the_worker_is_not_stopped(self):
        class Down(FakeRunApi):
            def workers(self):
                raise failover.BenchError("GET /v1/workers: HTTP 503")

            def submit(self, body):
                raise AssertionError("must not submit without a baseline")

        stopped = []
        with (
            mock.patch.object(failover, "shell", lambda c, timeout_s=120.0: stopped.append(c)),
            mock.patch.object(failover.time, "sleep", lambda s: None),
        ):
            result = failover.one_takeover(
                Down(), namespace(), {"A": ("stop A", "start A")}, 1, {}
            )
        self.assertEqual(result["outcome"], "skipped: no baseline")
        self.assertEqual(stopped, [])  # nothing was stopped


class Fake429Stack:
    """A fake HTTP layer: every POST is answered 429 with a long Retry-After."""

    def __init__(self):
        self.posts = 0

    def opener(self, request, timeout):
        if request.get_method() == "POST":
            self.posts += 1
            raise http_error(429, "3600")
        if request.full_url.endswith("/v1/workers"):
            return Response(json.dumps(LISTING_FRESH).encode())
        raise http_error(404)


def namespace(**kw):
    base = dict(
        landscape="kresna",
        members=10,
        steps=10,
        poll=0.001,
        runs=20,
        concurrency=4,
        stagger=0.0,
        timeout=5.0,
        repeat=10,
        victim=[("A", "stop A", "start A")],
        expect=["A", "B"],
        claim_timeout=1.0,
        takeover_timeout=1.0,
        restore_timeout=1.0,
        pause=0.0,
    )
    base.update(kw)
    return argparse.Namespace(**base)


class Orchestration(unittest.TestCase):
    def test_load_stops_submitting_after_a_long_retry_after(self):
        stack = Fake429Stack()
        api = failover.Api("https://example.test", opener=stack.opener)
        result = failover.load(api, namespace())
        self.assertLessEqual(stack.posts, 4)  # at most the runs already in flight
        self.assertIsNotNone(result["aborted"])
        self.assertLess(result["submitted"], 20)

    def test_main_exits_non_zero_on_long_retry_after(self):
        stack = Fake429Stack()
        api = failover.Api("https://example.test", opener=stack.opener)
        with (
            mock.patch.object(failover, "Api", lambda url: api),
            mock.patch("sys.stderr", io.StringIO()),
            mock.patch("sys.stdout", io.StringIO()),
        ):
            code = failover.main(["load", "--runs", "20", "--concurrency", "2", "--stagger", "0"])
        self.assertEqual(code, 2)
        self.assertLessEqual(stack.posts, 2)

    def test_takeover_stops_after_first_429_and_restores(self):
        stack = Fake429Stack()
        api = failover.Api("https://example.test", opener=stack.opener)
        with (
            mock.patch.object(failover.time, "sleep", lambda s: None),
            mock.patch("sys.stdout", io.StringIO()),
        ):
            result = failover.takeover(api, namespace())
        self.assertEqual(stack.posts, 1)
        self.assertEqual(result["attempts"], 1)
        self.assertIsNotNone(result["aborted"])
        self.assertEqual(result["unrestored"], [])


class FakeRunApi:
    """api for one_takeover: a run claimed by A, then finished by B after the stop."""

    base = "https://example.test"
    halted = None

    def __init__(self, stopped=False):
        self.stopped = stopped
        self.beat = 0

    def submit(self, body):
        return {"id": "run_1"}

    def run(self, run_id):
        if not self.stopped:
            return {"state": "running", "worker": "A"}
        return {"state": "succeeded", "worker": "B", "seed": 1}

    def workers(self):  # a live worker: last_seen_at changes on every poll
        self.beat += 1
        items = [dict(item, last_seen_at=f"2026-12-02T20:00:{self.beat:02d}Z") for item in LISTING_FRESH["items"]]
        return {"items": items}

    def request(self, method, path, body=None, raw=False):
        return b"{}" if "manifest" in path else b"II*\x00data"


class Interrupt(unittest.TestCase):
    def setUp(self):
        self.commands = []

    def fake_shell(self, interrupt_stop, start_codes):
        def fake(command, timeout_s=120.0):
            self.commands.append(command)
            if command == "stop A":
                if interrupt_stop:
                    raise KeyboardInterrupt
                return 0, 0.1
            return (start_codes.pop(0) if start_codes else 0), 0.1

        return fake

    def test_keyboard_interrupt_after_stop_still_restarts(self):
        pending = {}
        with (
            mock.patch.object(failover, "shell", self.fake_shell(True, [])),
            mock.patch.object(failover.time, "sleep", lambda s: None),
            self.assertRaises(KeyboardInterrupt),
        ):
            failover.one_takeover(
                FakeRunApi(), namespace(), {"A": ("stop A", "start A")}, 1, pending
            )
        self.assertIn("start A", self.commands)
        self.assertEqual(pending, {})

    def test_failed_restart_is_retried_then_reported(self):
        pending = {"A": "old"}
        err = io.StringIO()
        with (
            mock.patch.object(failover, "shell", self.fake_shell(False, [1] * 6)),
            mock.patch.object(failover.time, "sleep", lambda s: None),
            mock.patch("sys.stderr", err),
        ):
            left = failover.restore_all(
                FakeRunApi(True), {"A": ("stop A", "start A")}, pending, ["A"], 1.0
            )
        self.assertEqual(left, ["A"])
        self.assertIn("WORKER STILL STOPPED: A", err.getvalue())
        self.assertIn("start A", err.getvalue())
        self.assertGreaterEqual(self.commands.count("start A"), 3)

    def test_interrupt_during_outer_cleanup_prints_the_manual_command_first(self):
        err = io.StringIO()

        def interrupted(command, timeout_s=120.0):
            raise KeyboardInterrupt

        pending = {"A": "old"}
        with (
            mock.patch.object(failover, "shell", interrupted),
            mock.patch("sys.stderr", err),
            self.assertRaises(KeyboardInterrupt),
        ):
            failover.restore_all(
                FakeRunApi(True), {"A": ("stop A", "start A")}, pending, ["A"], 1.0
            )
        text = err.getvalue()
        self.assertEqual(pending, {"A": "old"})  # not confirmed restored
        self.assertGreaterEqual(text.count("Start it by hand: start A"), 2)  # before and after
        self.assertLess(text.index("RESTORING"), text.index("NOT CONFIRMED"))


if __name__ == "__main__":
    unittest.main()
