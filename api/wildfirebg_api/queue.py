# SPDX-License-Identifier: GPL-3.0-or-later
import hashlib
import json
import logging
import re
from importlib.resources import files
from uuid import uuid4

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from .cluster import Cluster, manifest_summary
from .models import ApiError, DomainError, ErrorCode
from .run_time import CPU_MAX_STEPS

logger = logging.getLogger(__name__)

RUN_ID = re.compile(r"run_[0-9a-f]{32}\Z")
# Stored in place of a client address once its retention has passed. Never a real address.
FORGOTTEN_ADDRESS = "forgotten"
# Retry-After, in seconds, when the queue is full: about the time a worker needs to free a place.
QUEUE_FULL_RETRY_AFTER_S = 60
# The advisory lock that serialises the queue-cap check of all clients. PostgreSQL keeps locks with
# two integer keys apart from the one-key (bigint) locks taken per client and per idempotency key.
ADMISSION_LOCK_SQL = "SELECT pg_advisory_xact_lock(77, 1)"
# Engine device settings that count as GPU workers (ADR-0029 item 13). Under auto, a long run
# tries CUDA only.
GPU_DEVICES = ("cuda", "auto")
# The feature level a worker declares in its claim: it stores horizon outputs and passes the
# step cap to the engine. Migration 0008 starts a run that needs it only for such a worker.
WORKER_FEATURES = "time-1"


class Queue:
    def __init__(self, database_url: str) -> None:
        self.database_url = database_url
        self.cluster = Cluster(self.connect)

    def connect(self) -> psycopg.Connection:
        conn = psycopg.connect(self.database_url, row_factory=dict_row, connect_timeout=3)
        conn.execute("SET TIME ZONE 'UTC'")
        return conn

    def migrate(self) -> None:
        with self.connect() as conn:
            for name in (
                "0001_init.sql",
                "0002_idempotency.sql",
                "0003_run_outputs.sql",
                "0004_queue_workers.sql",
                "0005_cluster_telemetry.sql",
                "0006_queued_at.sql",
                "0007_model_fence.sql",
                "0008_worker_device.sql",
            ):
                conn.execute(files("wildfirebg_api.migrations").joinpath(name).read_text())
            self.cluster.backfill(conn)

    def healthy(self) -> bool:
        with self.connect() as conn:
            conn.execute("SELECT 1 FROM runs LIMIT 1")
        return True

    def submit(
        self,
        request: dict,
        engine_request: dict,
        seed: int,
        client: str,
        rate_limit: int,
        idempotency_key: str | None = None,
        max_queued: int | None = None,
        model_version: str | None = None,
    ) -> dict:
        """Queue a run for ``client`` unless its hourly limit or the queue cap is reached.

        ``max_queued`` is the cap on runs queued by all clients together; None means no cap.
        ``model_version`` pins the run: only a worker declaring the same version may start it
        (ADR-0029). None leaves it unpinned, as runs made before the fence are.
        A replay of an idempotency key returns the earlier run before either limit applies.
        """
        with self.connect() as conn:
            digest = self._key_digest(idempotency_key) if idempotency_key is not None else None
            if digest is not None:
                # Serialize same-key creates across API processes before checking rate limits.
                conn.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s, 1))", (digest,))
                prior = self._replay(conn, request, digest)
                if prior is not None:
                    return prior
                conn.execute("DELETE FROM run_idempotency_keys WHERE key_digest = %s", (digest,))
            # Transaction-scoped per-client lock makes concurrent rate checks atomic.
            conn.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))", (client,))
            count = conn.execute(
                """SELECT count(*) AS n FROM runs WHERE client_address = %s
                AND created_at > CURRENT_TIMESTAMP - interval '1 hour'""",
                (client,),
            ).fetchone()
            if count["n"] >= rate_limit:
                raise DomainError(ErrorCode.rate_limited, 429, "Submission limit reached")
            if max_queued is not None:
                # Many clients together must not be able to bury the workers. One lock for all
                # clients, held until this transaction commits its insert, makes the count and
                # the insert atomic: two submissions can never both take the last place. It is
                # always taken after the per-client lock, so the two cannot deadlock.
                conn.execute(ADMISSION_LOCK_SQL)
                queued = conn.execute(
                    "SELECT count(*) AS n FROM runs WHERE state = 'queued'"
                ).fetchone()
                if queued["n"] >= max_queued:
                    raise DomainError(
                        ErrorCode.service_unavailable,
                        503,
                        "Queue is full",
                        retry_after=QUEUE_FULL_RETRY_AFTER_S,
                    )
            row = conn.execute(
                """INSERT INTO runs
                (id, state, request, engine_request, seed, client_address, model_version)
                VALUES (%s, 'queued', %s, %s, %s, %s, %s) RETURNING *""",
                (
                    "run_" + uuid4().hex,
                    Jsonb(request),
                    Jsonb(engine_request),
                    seed,
                    client,
                    model_version,
                ),
            ).fetchone()
            if digest is not None:
                conn.execute(
                    "INSERT INTO run_idempotency_keys (key_digest, run_id) VALUES (%s, %s)",
                    (digest, row["id"]),
                )
            return row

    @staticmethod
    def _key_digest(key: str) -> str:
        return hashlib.sha256(key.encode("ascii")).hexdigest()

    @staticmethod
    def _replay(conn: psycopg.Connection, request: dict, digest: str) -> dict | None:
        row = conn.execute(
            """SELECT r.* FROM run_idempotency_keys i JOIN runs r ON r.id = i.run_id
            WHERE i.key_digest = %s AND i.expires_at > clock_timestamp()""",
            (digest,),
        ).fetchone()
        if row is not None and row["request"] != request:
            raise DomainError(ErrorCode.invalid_request, 409, "Idempotency key payload differs")
        return row

    def replay(self, request: dict, idempotency_key: str) -> dict | None:
        with self.connect() as conn:
            return self._replay(conn, request, self._key_digest(idempotency_key))

    def get(self, run_id: str) -> dict:
        if not RUN_ID.fullmatch(run_id):
            raise DomainError(ErrorCode.run_not_found, 404)
        with self.connect() as conn:
            run = conn.execute(
                """SELECT r.*, CASE WHEN state = 'queued' THEN
                    (SELECT count(*) FROM runs q WHERE q.state = 'queued'
                     AND (q.created_at, q.id) <= (r.created_at, r.id))
                    ELSE NULL END AS queue_position
                FROM runs r WHERE r.id = %s""",
                (run_id,),
            ).fetchone()
        if run is None:
            raise DomainError(ErrorCode.run_not_found, 404)
        return run

    def claim(
        self,
        lease_seconds: float = 45,
        worker: str | None = None,
        claim_delay_s: float = 0,
        landscapes: list[str] | None = None,
        instance_id: str | None = None,
        model_version: str | None = None,
        device: str | None = None,
    ) -> dict | None:
        """Claim the oldest queued run this worker may take, or return None.

        ``claim_delay_s``: only runs queued (or requeued) for at least this long (a CPU worker
        waits so that a GPU worker is first). ``landscapes``: only runs for these landscape ids
        (None means any, an empty list means none). A claim sets the lease, counts the attempt
        and records the worker (ADR-0019). ``model_version``: the worker's model. Only runs
        pinned to it are taken; the version is declared to the database, whose trigger refuses
        any other start (ADR-0029). None takes only unpinned runs, as code before the fence did.
        ``device``: the worker's engine device setting. Unless it is in ``GPU_DEVICES``, runs over
        ``CPU_MAX_STEPS`` steps are skipped and wait for a GPU worker (ADR-0029 item 13). The
        device and ``WORKER_FEATURES`` are declared to the database too, whose trigger refuses a
        run that needs what a worker did not declare (migration 0008).
        """
        gpu = device in GPU_DEVICES
        with self.connect() as conn:
            if model_version is not None:
                # Transaction-local: the declaration ends with this claim's transaction.
                conn.execute(
                    "SELECT set_config('wildfire.worker_model_version', %s, true)",
                    (model_version,),
                )
            conn.execute(
                "SELECT set_config('wildfire.worker_device', %s, true),"
                " set_config('wildfire.worker_features', %s, true)",
                (device or "", WORKER_FEATURES),
            )
            registration = conn.execute(
                """SELECT public_name FROM worker_registry WHERE instance_id = %s
                AND last_seen_at > clock_timestamp() - interval '45 seconds' FOR SHARE""",
                (instance_id,),
            ).fetchone()
            return conn.execute(
                """UPDATE runs SET state = 'running',
                started_at = CURRENT_TIMESTAMP, finished_at = NULL, error = NULL,
                lease_until = CURRENT_TIMESTAMP + %s * interval '1 second', lease_token = %s,
                attempts = attempts + 1, worker = %s, worker_instance_id = %s, public_worker = %s
                WHERE id = (SELECT id FROM runs WHERE state = 'queued'
                    AND queued_at <= CURRENT_TIMESTAMP - %s * interval '1 second'
                    AND (%s::text[] IS NULL OR request->>'landscape_id' = ANY(%s::text[]))
                    AND model_version IS NOT DISTINCT FROM %s
                    AND (%s OR coalesce((engine_request->>'max_steps')::bigint, 0) <= %s)
                    ORDER BY created_at, id FOR UPDATE SKIP LOCKED LIMIT 1)
                RETURNING *""",
                (
                    lease_seconds,
                    uuid4().hex,
                    worker,
                    instance_id,
                    registration["public_name"] if registration else None,
                    claim_delay_s,
                    landscapes,
                    landscapes,
                    model_version,
                    gpu,
                    CPU_MAX_STEPS,
                ),
            ).fetchone()

    def report_model(
        self,
        instance_id: str,
        model_version: str,
        landscapes: list[str] | None = None,
        device: str | None = None,
    ) -> None:
        """Record that this worker process is alive, computes ``model_version`` and can serve
        ``landscapes`` (None: any) on its configured engine ``device`` (ADR-0029).

        Every worker reports, with or without a public name. Reports older than a day are
        deleted on the way, so the table holds only recent processes.
        """
        with self.connect() as conn:
            conn.execute(
                """INSERT INTO worker_models
                (instance_id, model_version, landscapes, device, last_seen_at)
                VALUES (%s, %s, %s, %s, clock_timestamp()) ON CONFLICT (instance_id) DO UPDATE
                SET model_version = EXCLUDED.model_version, landscapes = EXCLUDED.landscapes,
                device = EXCLUDED.device, last_seen_at = EXCLUDED.last_seen_at""",
                (instance_id, model_version, landscapes, device),
            )
            conn.execute(
                "DELETE FROM worker_models"
                " WHERE last_seen_at < clock_timestamp() - interval '1 day'"
            )

    def capable_worker_seen(
        self,
        model_version: str,
        landscape_id: str | None = None,
        within_s: float = 45,
        gpu: bool = False,
    ) -> bool:
        """True when a worker of ``model_version`` that serves ``landscape_id`` (None: any
        landscape) reported within the last ``within_s`` seconds. ``gpu``: it must also run on a
        GPU, as a run over ``CPU_MAX_STEPS`` steps needs (ADR-0029 item 13)."""
        with self.connect() as conn:
            return (
                conn.execute(
                    """SELECT 1 FROM worker_models WHERE model_version = %s
                    AND (%s::text IS NULL OR landscapes IS NULL OR %s::text = ANY(landscapes))
                    AND last_seen_at > clock_timestamp() - %s * interval '1 second'
                    AND (NOT %s OR device = ANY(%s)) LIMIT 1""",
                    (model_version, landscape_id, landscape_id, within_s, gpu, list(GPU_DEVICES)),
                ).fetchone()
                is not None
            )

    def fail_stale_queued(self, deadline_s: float) -> int:
        """Fail runs queued (or requeued) for longer than ``deadline_s``: none waits for ever.

        Only the API calls this, so the deadline is set in one place. Each run is logged as
        ``run_unclaimed`` with its id only. Returns the number failed.
        """
        error = ApiError(
            code=ErrorCode.service_unavailable, message="No worker could take this run"
        )
        with self.connect() as conn:
            rows = conn.execute(
                """UPDATE runs SET state = 'failed', error = %s, finished_at = CURRENT_TIMESTAMP
                WHERE state = 'queued'
                AND queued_at <= CURRENT_TIMESTAMP - %s * interval '1 second' RETURNING id""",
                (Jsonb(error.model_dump()), deadline_s),
            ).fetchall()
        for row in rows:
            logger.warning(json.dumps({"event": "run_unclaimed", "id": row["id"]}))
        return len(rows)

    def renew(self, run: dict, lease_seconds: float) -> bool:
        """Extend the lease of a run this worker still holds (the heartbeat).

        False when the lease was lost: the run was requeued, failed or finished, or the lease
        had already run out. A lost lease is never revived.
        """
        with self.connect() as conn:
            return (
                conn.execute(
                    """UPDATE runs SET lease_until = CURRENT_TIMESTAMP + %s * interval '1 second'
                    WHERE id = %s AND lease_token = %s AND state = 'running'
                    AND lease_until > CURRENT_TIMESTAMP""",
                    (lease_seconds, run["id"], run["lease_token"]),
                ).rowcount
                == 1
            )

    def requeue_expired(self, max_attempts: int = 3) -> int:
        """Deal with runs whose worker stopped renewing the lease.

        Below ``max_attempts`` claims the run goes back to the queue; at the limit it fails with
        ``engine_error``, so no run retries for ever. Each run touched leaves one log line
        with the worker that abandoned it. Returns the number of runs touched.
        """
        failure = ApiError(code=ErrorCode.engine_error, message="Engine run failed")
        with self.connect() as conn:
            failed = conn.execute(
                """UPDATE runs SET state = 'failed', error = %s,
                finished_at = CURRENT_TIMESTAMP, lease_until = NULL, lease_token = NULL
                WHERE state = 'running' AND lease_until <= CURRENT_TIMESTAMP
                AND attempts >= %s RETURNING id, worker, attempts""",
                (Jsonb(failure.model_dump()), max_attempts),
            ).fetchall()
            requeued = conn.execute(
                """UPDATE runs SET state = 'queued', lease_token = NULL,
                lease_until = NULL, started_at = NULL, public_worker = NULL,
                worker_instance_id = NULL, queued_at = CURRENT_TIMESTAMP
                WHERE state = 'running'
                AND lease_until <= CURRENT_TIMESTAMP AND attempts < %s
                RETURNING id, worker, attempts""",
                (max_attempts,),
            ).fetchall()
        for event, rows in (("run_abandoned", failed), ("run_requeued", requeued)):
            for row in rows:
                logger.warning(
                    json.dumps(
                        {
                            "event": event,
                            "id": row["id"],
                            "worker": row["worker"],
                            "attempts": row["attempts"],
                        }
                    )
                )
        return len(failed) + len(requeued)

    def finish(
        self, run: dict, error: ApiError | None, outputs: dict[str, bytes] | None = None
    ) -> bool:
        """Record the outcome of a run for the worker that still holds its lease.

        The state change and the output rows share one transaction (ADR-0019): a run is
        never ``succeeded`` without its outputs, and a worker that lost its lease stores
        nothing.
        """
        with self.connect() as conn:
            device, members, runtime = (
                manifest_summary(
                    (outputs or {}).get("run_manifest.json"), run["request"]["ensemble_size"]
                )
                if error is None
                else (None, None, None)
            )
            accepted = (
                conn.execute(
                    """UPDATE runs SET state = %s, error = %s,
                finished_at = CURRENT_TIMESTAMP, lease_until = NULL,
                computed_device = %s, computed_members = %s, compute_runtime_ms = %s,
                summary_recorded = true
                WHERE id = %s AND state = 'running' AND lease_token = %s
                AND lease_until > CURRENT_TIMESTAMP""",
                    (
                        "failed" if error else "succeeded",
                        Jsonb(error.model_dump()) if error else None,
                        device,
                        members,
                        runtime,
                        run["id"],
                        run["lease_token"],
                    ),
                ).rowcount
                == 1
            )
            if accepted and error is None:
                conn.execute(
                    """UPDATE worker_registry SET device = coalesce(%s, device)
                    WHERE instance_id = %s
                    AND public_name = %s""",
                    (device, run["worker_instance_id"], run["public_worker"]),
                )
                for name, content in (outputs or {}).items():
                    conn.execute(
                        "INSERT INTO run_outputs (run_id, name, content) VALUES (%s, %s, %s)",
                        (run["id"], name, content),
                    )
            return accepted

    def output(self, run_id: str, name: str) -> bytes | None:
        """Return one stored output file of a run, or None when it is not stored."""
        with self.connect() as conn:
            row = conn.execute(
                "SELECT content FROM run_outputs WHERE run_id = %s AND name = %s",
                (run_id, name),
            ).fetchone()
        return bytes(row["content"]) if row is not None else None

    def has_output(self, run_id: str, name: str) -> bool:
        """True when a stored output exists, without reading its content."""
        with self.connect() as conn:
            return (
                conn.execute(
                    "SELECT 1 FROM run_outputs WHERE run_id = %s AND name = %s", (run_id, name)
                ).fetchone()
                is not None
            )

    def expire_outputs(self, retention_hours: float) -> int:
        """Move old succeeded runs to ``expired`` and delete their outputs, in one statement.

        Returns the number of runs that expired. Idempotent: an expired run does not match again.
        """
        with self.connect() as conn:
            return conn.execute(
                """WITH expired AS (
                    UPDATE runs SET state = 'expired'
                    WHERE state = 'succeeded'
                    AND finished_at <= CURRENT_TIMESTAMP - %s * interval '1 hour'
                    RETURNING id
                ), removed AS (
                    DELETE FROM run_outputs WHERE run_id IN (SELECT id FROM expired)
                )
                SELECT count(*) AS n FROM expired""",
                (retention_hours,),
            ).fetchone()["n"]

    def forget_client_addresses(self, retention_hours: float) -> int:
        """Replace the client address of runs that finished more than ``retention_hours`` ago.

        The address is personal data and is only needed for the one-hour submission limit.
        The time counts from the end of the run (``finished_at``). A queued or running run keeps
        its address until it finishes, however old it is, so this never touches a row that a
        claim, a heartbeat or a finish is updating. Returns the number of runs changed.
        """
        with self.connect() as conn:
            return conn.execute(
                """UPDATE runs SET client_address = %s
                WHERE state IN ('succeeded', 'failed', 'expired')
                AND finished_at <= CURRENT_TIMESTAMP - %s * interval '1 hour'
                AND client_address <> %s""",
                (FORGOTTEN_ADDRESS, retention_hours, FORGOTTEN_ADDRESS),
            ).rowcount


if __name__ == "__main__":
    from .settings import Settings

    Queue(Settings().database_url).migrate()
