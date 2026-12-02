# SPDX-License-Identifier: GPL-3.0-or-later
import json
import math
import re
from collections.abc import Callable

import psycopg

PUBLIC_NAME = re.compile(r"[A-Za-z][A-Za-z0-9 -]{0,47}\Z")
HEARTBEAT_INTERVAL_S = 15
OFFLINE_AFTER_S = 45
CACHE_SECONDS = 5


def manifest_summary(
    content: bytes | None, requested: int
) -> tuple[str | None, int | None, float | None]:
    """Read verified engine fields only; never infer metrics from requested work."""
    try:
        manifest = json.loads(content or b"")
    except (ValueError, UnicodeError):
        return None, None, None
    if not isinstance(manifest, dict):
        return None, None, None
    device = manifest.get("device")
    if not (
        isinstance(device, str)
        and (device == "cpu" or (device.startswith("cuda:") and len(device) > 5))
    ):
        device = None
    members = manifest.get("ensemble_completed")
    if type(members) is not int or not 0 <= members <= requested:
        members = None
    runtime = manifest.get("runtime_ms")
    try:
        valid_runtime = type(runtime) in (int, float) and math.isfinite(runtime) and runtime >= 0
    except OverflowError:
        valid_runtime = False
    if not valid_runtime:
        runtime = None
    return device, members, runtime


class Cluster:
    def __init__(self, connect: Callable[[], psycopg.Connection]) -> None:
        self.connect = connect

    def announce(self, public_name: str, instance_id: str) -> bool:
        """Keep a live label's owner; replace only an offline process, atomically."""
        if not PUBLIC_NAME.fullmatch(public_name):
            raise ValueError("WILDFIRE_WORKER_PUBLIC_NAME is invalid")
        with self.connect() as conn:
            return (
                conn.execute(
                    """INSERT INTO worker_registry(public_name, instance_id, last_seen_at)
                VALUES (%s, %s, clock_timestamp()) ON CONFLICT(public_name) DO UPDATE
                SET instance_id = EXCLUDED.instance_id, last_seen_at = EXCLUDED.last_seen_at,
                    device = CASE WHEN worker_registry.instance_id = EXCLUDED.instance_id
                                  THEN worker_registry.device ELSE NULL END
                WHERE worker_registry.instance_id = EXCLUDED.instance_id
                    OR worker_registry.last_seen_at <= clock_timestamp() - interval '45 seconds'
                RETURNING public_name""",
                    (public_name, instance_id),
                ).fetchone()
                is not None
            )

    def workers(self) -> dict:
        with self.connect() as conn:
            rows = conn.execute(
                """WITH summaries AS (
                    SELECT public_worker, count(*) AS completed_runs,
                        percentile_cont(0.5) WITHIN GROUP (ORDER BY compute_runtime_ms)
                            AS median_run_ms
                    FROM runs WHERE state IN ('succeeded', 'expired')
                    GROUP BY public_worker
                ), seen AS (
                    SELECT w.*, greatest(0, extract(epoch FROM
                        (clock_timestamp() - last_seen_at)))::float AS age
                    FROM worker_registry w
                    WHERE last_seen_at > clock_timestamp() - interval '7 days'
                ) SELECT w.public_name AS name, w.device,
                    CASE WHEN w.age >= 45 THEN 'offline'
                         WHEN EXISTS (SELECT 1 FROM runs r
                            WHERE r.worker_instance_id = w.instance_id AND r.state = 'running'
                            AND r.lease_until > clock_timestamp()) THEN 'busy'
                         ELSE 'online' END AS state,
                    w.last_seen_at, w.age AS heartbeat_age_s,
                    CASE WHEN w.age >= 45 THEN w.last_seen_at + interval '45 seconds'
                         ELSE NULL END AS offline_since,
                    coalesce(s.completed_runs, 0) AS completed_runs, s.median_run_ms
                FROM seen w LEFT JOIN summaries s ON s.public_worker = w.public_name
                ORDER BY w.public_name"""
            ).fetchall()
        return {"items": rows}

    def stats(self) -> dict:
        with self.connect() as conn:
            rows = conn.execute(
                """SELECT computed_device AS device, count(*) AS computed_runs,
                    coalesce(sum(computed_members), 0)::bigint AS members_simulated
                FROM runs WHERE state IN ('succeeded', 'expired')
                GROUP BY computed_device ORDER BY computed_device NULLS LAST"""
            ).fetchall()
            queued = conn.execute(
                "SELECT count(*) AS n FROM runs WHERE state = 'queued'"
            ).fetchone()["n"]
        total = sum(row["computed_runs"] for row in rows)
        for row in rows:
            row["share"] = row["computed_runs"] / total if total else 0
        return {
            "computed_runs": total,
            "members_simulated": sum(row["members_simulated"] for row in rows),
            "queue_length": queued,
            "devices": rows,
        }

    @staticmethod
    def backfill(conn: psycopg.Connection) -> None:
        """An additive, idempotent backfill; never erase a retained summary."""
        rows = conn.execute(
            """SELECT r.id, r.request, o.content FROM runs r LEFT JOIN run_outputs o
                ON o.run_id = r.id AND o.name = 'run_manifest.json'
            WHERE NOT r.summary_recorded AND r.state IN ('succeeded', 'expired')
            FOR UPDATE OF r"""
        ).fetchall()
        for row in rows:
            device, members, runtime = manifest_summary(
                bytes(row["content"]) if row["content"] is not None else None,
                row["request"]["ensemble_size"],
            )
            conn.execute(
                """UPDATE runs SET computed_device = %s, computed_members = %s,
                compute_runtime_ms = %s, summary_recorded = true WHERE id = %s""",
                (device, members, runtime, row["id"]),
            )
