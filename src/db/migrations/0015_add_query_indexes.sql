-- 0015_add_query_indexes.sql
-- UP migration: add indexes for better log/audit/run query performance
PRAGMA foreign_keys = OFF;
BEGIN TRANSACTION;

-- Run instances: add indexes for status and start_ts filters
CREATE INDEX IF NOT EXISTS idx_runs_status ON run_instances(status);
CREATE INDEX IF NOT EXISTS idx_runs_start_ts ON run_instances(start_ts);
CREATE INDEX IF NOT EXISTS idx_runs_status_start ON run_instances(status, start_ts);

-- Audit events: add indexes for event_type and actor filters
CREATE INDEX IF NOT EXISTS idx_audit_event_type ON audit_events(event_type);
CREATE INDEX IF NOT EXISTS idx_audit_actor ON audit_events(actor);

COMMIT;
PRAGMA foreign_keys = ON;

-- DOWN migration:
-- DROP INDEX IF EXISTS idx_runs_status;
-- DROP INDEX IF EXISTS idx_runs_start_ts;
-- DROP INDEX IF EXISTS idx_runs_status_start;
-- DROP INDEX IF EXISTS idx_audit_event_type;
-- DROP INDEX IF EXISTS idx_audit_actor;
