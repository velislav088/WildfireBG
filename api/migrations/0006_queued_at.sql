-- SPDX-License-Identifier: GPL-3.0-or-later
-- The claim delay counts from the moment a run was (re)queued, not from its creation.
-- Adding a column with a constant-expression default is a metadata change on PostgreSQL 11+;
-- existing rows get the time of the migration, then are backfilled to created_at once.
DO $migration$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns
                   WHERE table_schema = current_schema() AND table_name = 'runs'
                   AND column_name = 'queued_at') THEN
        ALTER TABLE runs ADD COLUMN queued_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP;
        UPDATE runs SET queued_at = created_at;
    END IF;
END;
$migration$;
