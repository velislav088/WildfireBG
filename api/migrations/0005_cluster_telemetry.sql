-- SPDX-License-Identifier: GPL-3.0-or-later
CREATE TABLE IF NOT EXISTS worker_registry (
    public_name text PRIMARY KEY,
    instance_id text NOT NULL UNIQUE,
    last_seen_at timestamptz NOT NULL,
    device text
);
ALTER TABLE runs ADD COLUMN IF NOT EXISTS worker_instance_id text;
ALTER TABLE runs ADD COLUMN IF NOT EXISTS public_worker text;
ALTER TABLE runs ADD COLUMN IF NOT EXISTS computed_device text;
ALTER TABLE runs ADD COLUMN IF NOT EXISTS computed_members integer;
ALTER TABLE runs ADD COLUMN IF NOT EXISTS compute_runtime_ms double precision;
ALTER TABLE runs ADD COLUMN IF NOT EXISTS summary_recorded boolean NOT NULL DEFAULT false;
CREATE INDEX IF NOT EXISTS runs_public_summary ON runs(public_worker, computed_device)
    INCLUDE (computed_members, compute_runtime_ms) WHERE state IN ('succeeded', 'expired');
CREATE INDEX IF NOT EXISTS runs_instance_lease ON runs(worker_instance_id, lease_until)
    WHERE state = 'running';
CREATE INDEX IF NOT EXISTS worker_registry_seen ON worker_registry(last_seen_at);
