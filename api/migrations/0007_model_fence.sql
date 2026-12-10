-- SPDX-License-Identifier: GPL-3.0-or-later
-- ADR-0029 rollout fence. A run is pinned to the model version the API accepted it for, and the
-- database refuses to start it on a worker that does not declare that same version. Worker code
-- cannot get around it: old workers never declare a version, so their claims of pinned runs fail.
-- Runs created before this migration have no version and stay claimable by any worker; the queue
-- deadline removes any that linger. Safe to apply more than once.

ALTER TABLE runs ADD COLUMN IF NOT EXISTS model_version text;

-- Every worker reports its model here, named or not, so the API can refuse a run no live worker
-- could take. Rows older than a day are deleted by the next report.
CREATE TABLE IF NOT EXISTS worker_models (
    instance_id text PRIMARY KEY,
    model_version text NOT NULL,
    last_seen_at timestamptz NOT NULL
);

CREATE OR REPLACE FUNCTION runs_claim_fence() RETURNS trigger
LANGUAGE plpgsql AS $fence$
DECLARE
    declared text := current_setting('wildfire.worker_model_version', true);
BEGIN
    IF NEW.model_version IS NOT NULL
       AND (declared IS NULL OR declared = '' OR declared <> NEW.model_version) THEN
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
