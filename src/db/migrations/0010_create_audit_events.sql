-- 0010_create_audit_events.sql
-- UP migration: create audit_events table
PRAGMA foreign_keys = OFF;
BEGIN TRANSACTION;

CREATE TABLE IF NOT EXISTS audit_events (
  id TEXT PRIMARY KEY,
  ts INTEGER NOT NULL DEFAULT (strftime('%s','now')),
  event_type TEXT NOT NULL,
  actor TEXT,
  profile_id TEXT,
  details_json TEXT,
  FOREIGN KEY(profile_id) REFERENCES profiles(id) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS idx_audit_ts ON audit_events(ts);
CREATE INDEX IF NOT EXISTS idx_audit_profile ON audit_events(profile_id);

COMMIT;
PRAGMA foreign_keys = ON;

-- DOWN migration:
-- DROP INDEX IF EXISTS idx_audit_profile;
-- DROP INDEX IF EXISTS idx_audit_ts;
-- DROP TABLE IF EXISTS audit_events;
