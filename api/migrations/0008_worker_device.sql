-- SPDX-License-Identifier: GPL-3.0-or-later
-- ADR-0029 item 13: only GPU workers take runs over 1,000 steps. Each worker reports its configured
-- engine device (cpu, cuda or auto) with its model. NULL is a worker older than this migration,
-- which counts as a CPU worker. Additive; safe to apply more than once.
ALTER TABLE worker_models ADD COLUMN IF NOT EXISTS device text;
