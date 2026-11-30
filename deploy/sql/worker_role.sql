-- SPDX-License-Identifier: GPL-3.0-or-later
-- Apply with psql as the database owner after migrations, with -v worker_password=...
\set ON_ERROR_STOP on
BEGIN;

DO $role$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'wildfire_worker') THEN
        CREATE ROLE wildfire_worker;
    END IF;
END;
$role$;

SET LOCAL password_encryption = 'scram-sha-256';
ALTER ROLE wildfire_worker WITH LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE
    NOINHERIT NOREPLICATION NOBYPASSRLS PASSWORD :'worker_password';

GRANT CONNECT ON DATABASE :"DBNAME" TO wildfire_worker;
GRANT USAGE ON SCHEMA public TO wildfire_worker;
REVOKE ALL ON TABLE public.runs, public.run_outputs, public.run_idempotency_keys
    FROM wildfire_worker;

-- Claim, requeue, heartbeat and finish use runs. Its keys and tokens are supplied by the
-- application. There is no worker-registry table or sequence in these migrations.
GRANT SELECT, UPDATE ON TABLE public.runs TO wildfire_worker;
GRANT INSERT, DELETE ON TABLE public.run_outputs TO wildfire_worker;
-- The retention DELETE reads run_id in its WHERE clause.
GRANT SELECT (run_id) ON TABLE public.run_outputs TO wildfire_worker;

COMMIT;
