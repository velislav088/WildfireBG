#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Measure the public queue under load and worker takeover (T-038, Python 3.12, stdlib only).

Two subcommands against a running stack, by default the public one:

``load``      submit N runs with a small concurrency and record queue wait, compute time,
              total time, device and worker for each run, and the throughput.
``takeover``  submit a run, wait until a worker that has a stop command claims it, stop that
              worker in the middle of the run, then measure the time until another worker
              finishes the SAME run. The worker is started again afterwards. Repeat.

The script holds no secrets. How to stop and start a worker is passed in with ``--victim``
as ``NAME::STOP_COMMAND::START_COMMAND`` (NAME is the public worker name). The commands run
in a shell on this machine. Every submission counts against the per-client limit of the API
(30 an hour by default), so keep N small. A ``429`` is answered by waiting for ``Retry-After``
when that is short and by stopping otherwise. Never run this against a stack you do not own.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import statistics
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from uuid import uuid4

DEFAULT_BASE_URL = "https://homelab.tail2580a5.ts.net"
DEFAULT_EXPECTED = ("Homelab CPU", "Homelab GTX 1660", "Laptop RTX 5050")
# Kresna Gorge, forest near the tile centre (docs/demo.md).
IGNITION = {"lat": 41.80225, "lon": 23.15231}
TERMINAL = ("succeeded", "failed", "expired")
USER_AGENT = "WildfireBG-bench/1"
LONG_GET_SPACING_S = 10.0  # GETs while a long Retry-After is active
SUMMARY_KEYS = (
    "index",
    "outcome",
    "claimed_by",
    "reclaimed_by",
    "claim_to_stop_s",
    "takeover_s",
    "restored_s",
)


class BenchError(Exception):
    """A measurement could not continue; the message says why and is safe to print."""


class RateLimited(BenchError):
    """The API answered 429 with a Retry-After too long to wait for. Stop submitting."""


# ---------------------------------------------------------------- pure helpers


def parse_retry_after(value: str | None, default: float = 60.0) -> float:
    """Seconds from a ``Retry-After`` header (delta-seconds form); ``default`` if unusable."""
    if value is None:
        return default
    try:
        seconds = float(value.strip())
    except ValueError:
        return default
    return seconds if seconds >= 0 else default


def summarize(values: list[float]) -> dict[str, float | int | None]:
    """Count, min, median, mean, max and 95th percentile (nearest rank); None when empty."""
    if not values:
        return {"n": 0, "min": None, "median": None, "mean": None, "max": None, "p95": None}
    ordered = sorted(values)
    rank = max(1, -(-95 * len(ordered) // 100))  # ceil(0.95 * n)
    return {
        "n": len(ordered),
        "min": ordered[0],
        "median": statistics.median(ordered),
        "mean": statistics.fmean(ordered),
        "max": ordered[-1],
        "p95": ordered[rank - 1],
    }


def ms_to_s(value: float | int | None) -> float | None:
    return None if value is None else value / 1000.0


def throughput(completed: int, wall_s: float) -> float:
    """Completed runs per minute; 0 when no time passed."""
    return 0.0 if wall_s <= 0 else completed * 60.0 / wall_s


def run_body(landscape: str, members: int, steps: int) -> dict:
    return {
        "landscape_id": landscape,
        "ignition": dict(IGNITION),
        "wind": {"speed_ms": 6.0, "toward_deg": 225.0},
        "ensemble_size": members,
        "max_steps": steps,
    }


def run_timings(run: dict) -> dict:
    """Queue wait, run duration and total in seconds from a run object (None if unknown)."""
    return {
        "queue_wait_s": ms_to_s(run.get("queue_wait_ms")),
        "run_duration_s": ms_to_s(run.get("run_duration_ms")),
        "total_s": ms_to_s(run.get("total_duration_ms")),
    }


def parse_victim(text: str) -> tuple[str, str, str]:
    parts = text.split("::", 2)
    if len(parts) != 3 or not all(part.strip() for part in parts):
        raise argparse.ArgumentTypeError("use NAME::STOP_COMMAND::START_COMMAND")
    return parts[0].strip(), parts[1].strip(), parts[2].strip()


def positive(kind: type):
    def parse(text: str):
        value = kind(text)
        if value <= 0:
            raise argparse.ArgumentTypeError("must be greater than zero")
        return value

    return parse


def worker_online(workers: dict, name: str, max_heartbeat_age_s: float = 30.0) -> bool:
    """True when ``GET /v1/workers`` lists ``name`` as online or busy with a fresh heartbeat."""
    for item in workers.get("items", []):
        if item.get("name") == name:
            return (
                item.get("state") in ("online", "busy")
                and item.get("heartbeat_age_s", 1e9) <= max_heartbeat_age_s
            )
    return False


def parse_stamp(text: str | None) -> datetime | None:
    """Parse an API ``last_seen_at``. Only ever compared with other API timestamps."""
    try:
        value = datetime.fromisoformat(text) if text else None
    except (ValueError, TypeError):
        return None
    return value if value is not None and value.tzinfo else None


def heartbeat_value(workers: dict, name: str) -> str | None:
    """A valid ``last_seen_at`` of ``name`` when it is online or busy, else None."""
    for item in workers.get("items", []):
        if item.get("name") == name and item.get("state") in ("online", "busy"):
            value = item.get("last_seen_at")
            return value if parse_stamp(value) is not None else None
    return None


def latest_stamp(*values: str | None) -> str | None:
    """The newest valid timestamp among ``values`` (by parsed value), or None."""
    valid = [v for v in values if parse_stamp(v) is not None]
    return max(valid, key=parse_stamp) if valid else None


def classify_takeover(victim: str, claimed_by: str | None, final: dict | None) -> str:
    """One word for the outcome of a takeover attempt.

    ``ok``: another worker finished the same run after the victim was stopped.
    ``finished_before_stop``: the victim completed it first (run too short; not a sample).
    ``claimed_by_other``: a worker without a stop command took the run (not a sample).
    ``not_observed``: no claim was seen. ``failed``: the run did not end ``succeeded``.
    """
    if claimed_by is None:
        return "not_observed"
    if not victim:
        return "claimed_by_other"
    if final is None or final.get("state") != "succeeded":
        return "failed"
    return "finished_before_stop" if final.get("worker") == victim else "ok"


def now_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# ---------------------------------------------------------------- HTTP client


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class Api:
    """Minimal JSON client. ``opener`` and ``sleep`` are injectable so tests use no network."""

    def __init__(
        self,
        base_url: str,
        *,
        opener: Callable | None = None,
        sleep: Callable[[float], None] = time.sleep,
        max_retry_wait_s: float = 10.0,
        timeout_s: float = 20.0,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        parts = urllib.parse.urlsplit(base_url)
        if parts.scheme not in ("http", "https") or not parts.hostname or parts.query:
            raise BenchError("base URL must be http(s) without a query")
        if parts.username or parts.password:
            raise BenchError("base URL must not contain credentials")
        self.base = base_url.rstrip("/")
        self._open = opener or urllib.request.build_opener(NoRedirect).open
        self.sleep = sleep
        self.max_retry_wait_s = max_retry_wait_s
        self.timeout_s = timeout_s
        self.rate_limit_waits = 0
        self.clock = clock
        self.halted: str | None = None  # set by a long 429: nothing more is submitted
        self._cooldown_until = 0.0  # shared by all threads after a short 429
        self._long_until = 0.0  # end of the longest Retry-After seen; GETs are spaced until then
        self._next_get = 0.0
        self._lock = threading.Lock()

    def _wait_turn(self, submitting: bool) -> None:
        """Sleep in short slices until this request may be sent.

        Everything is re-read under the lock after every slice, because another thread may have
        extended the cooldown or halted everything meanwhile. A POST never goes out once halted.
        While a long Retry-After is active a GET may still go out (restoring a stopped worker
        matters more than the limit), but at most one per ``LONG_GET_SPACING_S``.
        """
        while True:
            with self._lock:
                if submitting and self.halted:
                    raise RateLimited(self.halted)
                now = self.clock()
                spaced = not submitting and now < self._long_until
                deadline = self._cooldown_until
                if spaced:
                    deadline = max(deadline, self._next_get)
                if deadline <= now:
                    if spaced:
                        self._next_get = now + LONG_GET_SPACING_S
                    return
            self.sleep(min(deadline - now, 0.5))

    def request(self, method: str, path: str, body: dict | None = None, *, raw: bool = False):
        """Return parsed JSON (or bytes when ``raw``). Honour a short 429, raise on the rest."""
        headers = {"Accept": "application/json", "User-Agent": USER_AGENT}
        data = None
        if body is not None:
            data = json.dumps(body).encode()
            headers["Content-Type"] = "application/json"
            # One key per intended run: a retry after a 429 cannot queue a second run.
            headers["Idempotency-Key"] = uuid4().hex
        for attempt in range(4):
            self._wait_turn(method == "POST")
            request = urllib.request.Request(
                self.base + path, data=data, headers=headers, method=method
            )
            try:
                with self._open(request, timeout=self.timeout_s) as response:
                    content = response.read(33554433)
                    if len(content) > 33554432:
                        raise BenchError(f"{path}: response too large")
                    return content if raw else json.loads(content)
            except urllib.error.HTTPError as exc:
                status, retry_after = exc.code, exc.headers.get("Retry-After")
                exc.close()
                if status == 429:
                    wait = parse_retry_after(retry_after)
                    if wait > self.max_retry_wait_s or attempt == 3:
                        message = (
                            f"{method} {path}: rate limited, Retry-After {wait:g} s "
                            f"(limit for waiting {self.max_retry_wait_s:g} s)"
                        )
                        with self._lock:  # any long Retry-After stops all submissions
                            self.halted = self.halted or message
                            self._long_until = max(self._long_until, self.clock() + wait)
                            self._next_get = max(
                                self._next_get, self.clock() + LONG_GET_SPACING_S
                            )
                        raise RateLimited(message) from None
                    with self._lock:
                        self.rate_limit_waits += 1
                        self._cooldown_until = max(self._cooldown_until, self.clock() + wait)
                    continue
                raise BenchError(f"{method} {path}: HTTP {status}") from None
            except (OSError, ValueError) as exc:
                raise BenchError(f"{method} {path}: {type(exc).__name__}") from None
        raise BenchError(f"{method} {path}: gave up")

    def submit(self, body: dict) -> dict:
        return self.request("POST", "/v1/runs", body)

    def run(self, run_id: str) -> dict:
        return self.request("GET", f"/v1/runs/{run_id}")

    def workers(self) -> dict:
        return self.request("GET", "/v1/workers")

    def stats(self) -> dict:
        return self.request("GET", "/v1/stats")


# ---------------------------------------------------------------- load


def one_load_run(api: Api, body: dict, poll_s: float, timeout_s: float) -> dict:
    started = time.monotonic()
    record: dict = {"ok": False}
    try:
        run_id = api.submit(body)["id"]
        record["id"] = run_id
        while True:
            run = api.run(run_id)
            if run["state"] in TERMINAL:
                break
            if time.monotonic() - started > timeout_s:
                raise BenchError("run did not finish in time")
            time.sleep(poll_s)
        record.update(
            state=run["state"],
            worker=run.get("worker"),
            device=run.get("device"),
            client_total_s=round(time.monotonic() - started, 3),
            **run_timings(run),
        )
        if run["state"] == "succeeded":
            record["ok"] = True
            manifest = api.request("GET", f"/v1/runs/{run_id}/manifest")
            record["compute_s"] = ms_to_s(manifest.get("runtime_ms"))
    except BenchError as exc:
        record["error"] = str(exc)
    return record


def summarize_load(records: list[dict]) -> dict:
    """Per device and overall statistics (seconds) for the successful runs."""
    groups: dict[str, list[dict]] = {"all": [r for r in records if r.get("ok")]}
    for record in groups["all"]:
        groups.setdefault(record.get("device") or "unknown", []).append(record)
    result = {}
    for name, items in groups.items():
        result[name] = {
            key: summarize([r[key] for r in items if r.get(key) is not None])
            for key in ("queue_wait_s", "compute_s", "run_duration_s", "total_s")
        }
        result[name]["runs"] = len(items)
    return result


def load(api: Api, args: argparse.Namespace) -> dict:
    body = run_body(args.landscape, args.members, args.steps)
    wall_start = time.monotonic()
    with ThreadPoolExecutor(max_workers=args.concurrency) as pool:
        futures = []
        for _ in range(args.runs):
            if api.halted:
                break
            futures.append(pool.submit(one_load_run, api, body, args.poll, args.timeout))
            time.sleep(args.stagger)
        records = [f.result() for f in futures]
    wall = time.monotonic() - wall_start
    completed = sum(r["ok"] for r in records)
    return {
        "kind": "load",
        "date": now_utc(),
        "base_url": api.base,
        "request": body,
        "runs": args.runs,
        "submitted": len(records),
        "aborted": api.halted,
        "concurrency": args.concurrency,
        "wall_s": round(wall, 3),
        "completed": completed,
        "throughput_per_min": round(throughput(completed, wall), 3),
        "rate_limit_waits": api.rate_limit_waits,
        "summary": summarize_load(records),
        "records": records,
    }


# ---------------------------------------------------------------- takeover


def shell(command: str, timeout_s: float = 120.0) -> tuple[int, float]:
    """Run an operator-supplied command; return its exit code and seconds."""
    started = time.monotonic()
    try:
        code = subprocess.run(
            command,
            shell=True,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=timeout_s,
        ).returncode
    except subprocess.TimeoutExpired:
        code = -1
    return code, time.monotonic() - started


def wait_workers_online(api: Api, names, timeout_s: float, poll_s: float = 3.0) -> float | None:
    """Seconds until every name is online with a fresh heartbeat; None on timeout."""
    started = time.monotonic()
    while True:
        try:
            listing = api.workers()
            if all(worker_online(listing, name) for name in names):
                return time.monotonic() - started
        except BenchError:
            pass
        if time.monotonic() - started > timeout_s:
            return None
        time.sleep(poll_s)


def restore_worker(
    api: Api,
    name: str,
    start_command: str,
    timeout_s: float,
    before: str | None = None,
    *,
    run: Callable[[str], tuple[int, float]] | None = None,
    sleep: Callable[[float], None] | None = None,
    clock: Callable[[], float] | None = None,
    attempts: int = 3,
    pause_s: float = 5.0,
    poll_s: float = 3.0,
) -> float | None:
    """Start a stopped worker and wait until it is seen heartbeating again.

    No local clock is compared. ``before`` is the newest ``last_seen_at`` read before the stop.
    After the start command exits 0 the worker counts as restored when it is online or busy and
    its ``last_seen_at`` has taken TWO distinct values, both strictly newer than ``before`` (as
    parsed timestamps, compared only with each other): a live worker heartbeats every 15 s, a
    stale or cached value never changes or is not newer. Without a valid ``before`` nothing is
    confirmed (the worker is still started). Polling goes on until ``timeout_s``. A failed start
    is retried up to ``attempts`` times with a pause. Returns seconds until confirmed, or None.
    """
    run, sleep, clock = run or shell, sleep or time.sleep, clock or time.monotonic
    began = clock()
    for attempt in range(attempts):
        if attempt:
            sleep(pause_s)
        code, _ = run(start_command)
        if code != 0:
            continue
        restarted, seen = clock(), []
        floor = parse_stamp(before)
        while True:
            try:
                value = heartbeat_value(api.workers(), name)
                if (
                    floor is not None
                    and value is not None
                    and parse_stamp(value) > floor
                    and value not in seen
                ):
                    seen.append(value)
                if len(seen) >= 2:
                    return clock() - began
            except BenchError:  # a failed or rate-limited poll is just tried again
                pass
            if clock() - restarted > timeout_s:
                break
            sleep(poll_s)
    return None


def watch_after_stop(api: Api, run_id: str, claimed_by: str, t_stop: float, args) -> dict:
    """Poll the run after the stop until it ends; return the takeover milestones."""
    out: dict = {"requeued_s": None, "reclaimed_s": None, "reclaimed_by": None}
    while time.monotonic() - t_stop < args.takeover_timeout:
        run = api.run(run_id)
        elapsed = time.monotonic() - t_stop
        if run["state"] == "queued" and out["requeued_s"] is None:
            out["requeued_s"] = round(elapsed, 3)
        other = run.get("worker") not in (None, claimed_by)
        if run["state"] in ("running", *TERMINAL) and other and out["reclaimed_s"] is None:
            out["reclaimed_s"], out["reclaimed_by"] = round(elapsed, 3), run["worker"]
        if run["state"] in TERMINAL:
            out["takeover_s"] = round(elapsed, 3)
            break
        time.sleep(args.poll)
    return out


def result_evidence(api: Api, run_id: str, final: dict) -> dict:
    """Identity of the stored result: seed, device and a SHA-256 of the burn probability."""
    manifest = json.loads(api.request("GET", f"/v1/runs/{run_id}/manifest", raw=True))
    tif = api.request("GET", f"/v1/runs/{run_id}/burn_probability.tif", raw=True)
    return {
        "seed": final.get("seed"),
        "manifest_seed": manifest.get("seed"),
        "manifest_device": manifest.get("device"),
        "tif_bytes": len(tif),
        "tif_valid": tif[:4] in (b"II*\x00", b"MM\x00*"),
        "tif_sha256": hashlib.sha256(tif).hexdigest(),
    }


BASELINE_SPACING_S = 5.5  # longer than the API's 5 s cache, so two reads differ if it moves


def read_baselines(api: Api, names, reads: int = 3) -> dict[str, str]:
    """Newest ``last_seen_at`` of the last two valid reads, per worker; absent if unreadable.

    Up to ``reads`` reads, spaced past the API cache. A worker needs two valid reads, or the
    caller must not stop it (nothing could prove its return).
    """
    seen: dict[str, list[str]] = {name: [] for name in names}
    for attempt in range(reads):
        if attempt:
            time.sleep(BASELINE_SPACING_S)
        try:
            listing = api.workers()
        except BenchError:
            continue
        for name in names:
            value = heartbeat_value(listing, name)
            if value is not None:
                seen[name].append(value)
        if all(len(values) >= 2 for values in seen.values()):
            break
    return {n: latest_stamp(*v[-2:]) for n, v in seen.items() if len(v) >= 2}


def one_takeover(
    api: Api, args: argparse.Namespace, victims: dict, index: int, pending: dict
) -> dict:
    result: dict = {"index": index, "date": now_utc(), "outcome": "failed"}
    body = run_body(args.landscape, args.members, args.steps)
    stopped = ""
    baselines = read_baselines(api, victims)
    if len(baselines) < len(victims):  # never stop a worker whose return cannot be proved
        result["outcome"] = "skipped: no baseline"
        return result
    try:
        t_submit = time.monotonic()
        run_id = api.submit(body)["id"]
        result["id"] = run_id
        claimed_by = None
        run: dict = {}
        while True:  # wait until a worker has claimed it
            run = api.run(run_id)
            if run["state"] == "running" and run.get("worker"):
                claimed_by = run["worker"]
                break
            if run["state"] in TERMINAL or time.monotonic() - t_submit > args.claim_timeout:
                break
            time.sleep(args.poll)
        t_claim = time.monotonic()
        result["claimed_by"] = claimed_by
        result["claim_wait_s"] = round(t_claim - t_submit, 3)
        if claimed_by in victims:
            stopped = claimed_by
            try:  # one more read right before the stop; the baseline is the newest of all
                fresh = heartbeat_value(api.workers(), stopped)
            except BenchError:
                fresh = None
            # needs a confirmed restart, even if the stop is interrupted
            pending[stopped] = latest_stamp(baselines[stopped], fresh)
            code, stop_s = shell(victims[claimed_by][0])
            t_stop = time.monotonic()
            result["stop_exit"], result["stop_cmd_s"] = code, round(stop_s, 3)
            result["claim_to_stop_s"] = round(t_stop - t_claim, 3)
            result.update(watch_after_stop(api, run_id, claimed_by, t_stop, args))
        else:  # let it finish so the queue stays clean
            while run.get("state") not in TERMINAL:
                if time.monotonic() - t_submit > args.takeover_timeout:
                    break
                time.sleep(args.poll)
                run = api.run(run_id)
        final = api.run(run_id)
        result.update(
            final_state=final["state"],
            final_worker=final.get("worker"),
            device=final.get("device"),
            run_duration_s=ms_to_s(final.get("run_duration_ms")),
            total_s=ms_to_s(final.get("total_duration_ms")),
        )
        result["outcome"] = classify_takeover(stopped, claimed_by, final)
        if final["state"] == "succeeded":
            result.update(result_evidence(api, run_id, final))
    except BenchError as exc:
        result["error"] = str(exc)
    finally:
        if stopped:
            back = restore_worker(
                api, stopped, victims[stopped][1], args.restore_timeout, pending.get(stopped)
            )
            result["restored_s"] = None if back is None else round(back, 1)
            if back is not None:
                pending.pop(stopped, None)
    return result


def restore_all(api: Api, victims: dict, pending: dict, expected, timeout_s: float) -> list[str]:
    """Start again every worker whose restart is not confirmed; return the names still down.

    The manual start commands are printed to stderr FIRST, so that an interruption of the
    restart (Ctrl-C, even twice) still leaves the recovery instructions on the screen.
    """

    def say(prefix: str) -> None:
        for name in sorted(pending):
            command = victims[name][1]
            print(f"{prefix}: {name}. Start it by hand: {command}", file=sys.stderr, flush=True)

    say("RESTORING (if this is interrupted, the worker stays stopped)")
    try:
        for name in sorted(pending):
            if restore_worker(api, name, victims[name][1], timeout_s, pending[name]) is not None:
                pending.pop(name)
    except BaseException:
        say("WORKER NOT CONFIRMED RESTORED")
        raise
    say("WORKER STILL STOPPED")
    if not pending:
        wait_workers_online(api, expected, timeout_s)
    return sorted(pending)


def takeover(api: Api, args: argparse.Namespace) -> dict:
    victims = {name: (stop, start) for name, stop, start in args.victim}
    if not victims:
        raise BenchError("give at least one --victim NAME::STOP::START")
    expected = args.expect or list(DEFAULT_EXPECTED)
    records: list[dict] = []
    pending: dict[str, str | None] = {}
    unrestored: list[str] = []
    try:
        for index in range(1, args.repeat + 1):
            if wait_workers_online(api, expected, args.restore_timeout) is None:
                raise BenchError(f"before attempt {index}: not all of {expected} are online")
            record = one_takeover(api, args, victims, index, pending)
            records.append(record)
            print(json.dumps({k: record.get(k) for k in SUMMARY_KEYS}), flush=True)
            if api.halted:  # a long Retry-After: stop at once, no further submissions
                break
            time.sleep(args.pause)
    finally:
        # Whatever happened above (error, Ctrl-C), no worker stays stopped.
        unrestored = restore_all(api, victims, pending, expected, args.restore_timeout)
    good = [r for r in records if r["outcome"] == "ok" and "takeover_s" in r]
    return {
        "kind": "takeover",
        "date": now_utc(),
        "base_url": api.base,
        "request": run_body(args.landscape, args.members, args.steps),
        "requested_attempts": args.repeat,
        "attempts": len(records),
        "aborted": api.halted,
        "unrestored": unrestored,
        "samples": len(good),
        "takeover_s": summarize([r["takeover_s"] for r in good]),
        "reclaimed_s": summarize([r["reclaimed_s"] for r in good if r.get("reclaimed_s")]),
        "records": records,
    }


# ---------------------------------------------------------------- output and CLI


def write_outputs(result: dict, out: str | None) -> None:
    if not out:
        return
    with open(out + ".json", "w", encoding="utf-8") as handle:
        json.dump(result, handle, indent=2, ensure_ascii=False)
        handle.write("\n")
    records = result["records"]
    columns = sorted({key for record in records for key in record})
    with open(out + ".csv", "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        writer.writerows(records)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL)
    parser.add_argument("--landscape", default="kresna")
    parser.add_argument("--members", type=positive(int), default=200)
    parser.add_argument("--steps", type=positive(int), default=400)
    parser.add_argument("--poll", type=positive(float), default=0.25, help="poll seconds")
    parser.add_argument("--out", help="write OUT.json and OUT.csv")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("load", help="submit N runs with a small concurrency")
    p.add_argument("--runs", type=positive(int), default=20)
    p.add_argument("--concurrency", type=positive(int), default=4)
    p.add_argument("--stagger", type=float, default=0.2, help="seconds between submissions")
    p.add_argument("--timeout", type=positive(float), default=600.0)
    p = sub.add_parser("takeover", help="stop the worker that claimed a run")
    p.add_argument("--repeat", type=positive(int), default=10)
    p.add_argument(
        "--victim",
        action="append",
        type=parse_victim,
        default=[],
        help="NAME::STOP_COMMAND::START_COMMAND (repeatable)",
    )
    p.add_argument("--expect", action="append", help="worker that must be online (repeatable)")
    p.add_argument("--claim-timeout", type=positive(float), default=60.0)
    p.add_argument("--takeover-timeout", type=positive(float), default=400.0)
    p.add_argument("--restore-timeout", type=positive(float), default=60.0)
    p.add_argument("--pause", type=float, default=10.0, help="seconds between attempts")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        api = Api(args.base_url)
        result = load(api, args) if args.command == "load" else takeover(api, args)
    except BenchError as exc:
        print(f"FAIL {exc}", file=sys.stderr)
        return 1
    write_outputs(result, args.out)
    print(json.dumps({k: v for k, v in result.items() if k != "records"}, indent=2))
    if result.get("aborted"):
        done = result.get("attempts", result.get("submitted"))
        print(f"FAIL stopped early after {done} submissions: {result['aborted']}", file=sys.stderr)
        return 2
    if result.get("unrestored"):
        print(f"FAIL workers still stopped: {result['unrestored']}", file=sys.stderr)
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
