-- SPDX-License-Identifier: GPL-3.0-or-later
-- ADR-0029 rollout fence. A run is pinned to the model version the API accepted it for, and the
-- database starts it only on a worker that declares that same version. The rule is symmetric:
-- a worker that declares a version starts only runs pinned to it, and a worker that declares
-- nothing (code older than this migration) starts only unpinned runs. Safe to apply more than once.

DO $migration$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns
                   WHERE table_schema = current_schema() AND table_name = 'runs'
                   AND column_name = 'model_version') THEN
        ALTER TABLE runs ADD COLUMN model_version text;
        -- Runs still waiting or computing when the fence arrives were accepted for the only model
        -- that existed then. This literal is that model and must never change with the config.
        UPDATE runs SET model_version = '0.3-provisional' WHERE state IN ('queued', 'running');
    END IF;
END;
$migration$;

-- Every worker reports its model, and the landscapes it can serve (NULL: any), so the API can
-- refuse a run no live worker could take. Reports older than a day are deleted by the next one.
CREATE TABLE IF NOT EXISTS worker_models (
    instance_id text PRIMARY KEY,
    model_version text NOT NULL,
    landscapes text[],
    last_seen_at timestamptz NOT NULL
);

CREATE OR REPLACE FUNCTION runs_claim_fence() RETURNS trigger
LANGUAGE plpgsql AS $fence$
DECLARE
    declared text := NULLIF(current_setting('wildfire.worker_model_version', true), '');
BEGIN
    IF NEW.model_version IS DISTINCT FROM declared THEN
        RAISE EXCEPTION 'worker model version does not match the run'
            USING ERRCODE = 'WF001';
    END IF;
    RETURN NEW;
END;
$fence$;

DROP TRIGGER IF EXISTS runs_claim_fence ON runs;
CREATE TRIGGER runs_claim_fence
    BEFORE UPDATE ON runs
    FOR EACH ROW
    WHEN (OLD.state = 'queued' AND NEW.state = 'running')
    EXECUTE FUNCTION runs_claim_fence();
