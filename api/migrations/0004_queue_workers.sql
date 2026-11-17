-- SPDX-License-Identifier: GPL-3.0-or-later
-- Queue rules for workers on several machines (ADR-0019). Additive; safe to apply twice.
-- attempts counts claims of a run; worker names the process that last claimed it. Neither is in
-- any API response.
ALTER TABLE runs ADD COLUMN IF NOT EXISTS attempts integer NOT NULL DEFAULT 0;
ALTER TABLE runs ADD COLUMN IF NOT EXISTS worker text;
