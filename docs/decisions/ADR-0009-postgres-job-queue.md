# ADR-0009: PostgreSQL as the job queue

- **Status:** Accepted. The clause on where results are stored is replaced by ADR-0019.
- **Date:** 2026-11-08

## Context

Simulation runs are queued by the API and executed by a worker. The project needs a
queue that is reliable, easy to explain and needs no extra service.

## Decision

- Jobs are rows in a `runs` table in PostgreSQL 16.
- Workers claim work with `SELECT ... FOR UPDATE SKIP LOCKED`, which is safe with several
  workers and needs no broker.
- A run has states `queued`, `running`, `succeeded`, `failed`, `expired`. A lease
  timestamp lets a stalled run be re-queued.
- Results are files under the runs directory. The database holds metadata and paths only.

## Consequences

- One fewer service to run, deploy and explain.
- The queue is a bounded interface (`api/queue.py`). Replacing it with Redis or a broker
  later means changing that module, not the API routes.
- Throughput is adequate for a demo with a few concurrent users. It is not a
  high-throughput design, and the report should say so.

## Alternatives considered

- **Redis with RQ or Celery.** Mature, but adds a service and more configuration.
- **RabbitMQ.** More than the workload needs.
