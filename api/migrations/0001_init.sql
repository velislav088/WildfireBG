-- SPDX-License-Identifier: GPL-3.0-or-later
CREATE TABLE IF NOT EXISTS runs (
    id text PRIMARY KEY,
    state text NOT NULL CHECK (state IN ('queued','running','succeeded','failed','expired')),
    created_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP,
    started_at timestamptz,
    finished_at timestamptz,
    request jsonb NOT NULL,
    engine_request jsonb NOT NULL,
    seed numeric(20,0) NOT NULL,
    client_address text NOT NULL,
    error jsonb,
    lease_until timestamptz,
    lease_token text
);
CREATE INDEX IF NOT EXISTS runs_queued ON runs(created_at) WHERE state = 'queued';
CREATE INDEX IF NOT EXISTS runs_client_created ON runs(client_address, created_at);
