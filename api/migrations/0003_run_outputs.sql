-- SPDX-License-Identifier: GPL-3.0-or-later
-- Output files of a succeeded run (ADR-0019). Additive; safe to apply twice.
CREATE TABLE IF NOT EXISTS run_outputs (
    run_id text NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
    name text NOT NULL,
    content bytea NOT NULL,
    stored_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (run_id, name)
);
