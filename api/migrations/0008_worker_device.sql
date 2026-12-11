-- SPDX-License-Identifier: GPL-3.0-or-later
-- ADR-0029 items 9 and 13: runs in simulated time. Additive; safe to apply more than once.

-- Each worker reports its configured engine device (cpu, cuda or auto) with its model, so the API
-- can refuse a long run that no live GPU worker could take. NULL is a worker older than this
-- migration, which counts as a CPU worker.
ALTER TABLE worker_models ADD COLUMN IF NOT EXISTS device text;

-- The capability fence, beside the model fence of migration 0007 and enforced the same way: by the
-- database, not by worker code. A worker declares in its claim transaction its device
-- (wildfire.worker_device) and its feature level (wildfire.worker_features, 'time-1': it passes
-- the step cap to the engine and stores horizon outputs). A run is started only on a worker that
-- declared what the run needs:
--   * more than 1,000 steps: a GPU device, cuda or auto;
--   * request schema 2 or any horizons_min: the feature level time-1.
-- Workers on older code declare neither, so they keep ordinary short runs and cannot start these.
CREATE OR REPLACE FUNCTION runs_capability_fence() RETURNS trigger
LANGUAGE plpgsql AS $fence$
DECLARE
    device text := NULLIF(current_setting('wildfire.worker_device', true), '');
    features text[] := string_to_array(
        NULLIF(current_setting('wildfire.worker_features', true), ''), ',');
    request jsonb := NEW.engine_request;
BEGIN
    IF jsonb_typeof(request -> 'max_steps') = 'number'
            AND (request ->> 'max_steps')::numeric > 1000
            AND device IS DISTINCT FROM 'cuda' AND device IS DISTINCT FROM 'auto' THEN
        RAISE EXCEPTION 'run needs a GPU worker' USING ERRCODE = 'WF002';
    END IF;
    IF (request ? 'horizons_min' OR coalesce(request ->> 'schema_version', '1') <> '1')
            AND NOT coalesce('time-1' = ANY(features), false) THEN
        RAISE EXCEPTION 'run needs worker feature time-1' USING ERRCODE = 'WF002';
    END IF;
    RETURN NEW;
END;
$fence$;

-- Both fences fire on every entry into running, not only from queued: a role that may update runs
-- could otherwise move a run to failed and then to running. This also closes that gap in the model
-- fence of migration 0007, whose trigger is redefined here (its function is unchanged).
DROP TRIGGER IF EXISTS runs_capability_fence ON runs;
CREATE TRIGGER runs_capability_fence
    BEFORE UPDATE ON runs
    FOR EACH ROW
    WHEN (OLD.state IS DISTINCT FROM 'running' AND NEW.state = 'running')
    EXECUTE FUNCTION runs_capability_fence();

DROP TRIGGER IF EXISTS runs_claim_fence ON runs;
CREATE TRIGGER runs_claim_fence
    BEFORE UPDATE ON runs
    FOR EACH ROW
    WHEN (OLD.state IS DISTINCT FROM 'running' AND NEW.state = 'running')
    EXECUTE FUNCTION runs_claim_fence();
