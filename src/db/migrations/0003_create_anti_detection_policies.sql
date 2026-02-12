-- 0003_create_anti_detection_policies.sql
-- UP migration: create anti_detection_policies table
PRAGMA foreign_keys = OFF;
BEGIN TRANSACTION;

CREATE TABLE IF NOT EXISTS anti_detection_policies (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  enabled INTEGER NOT NULL DEFAULT 0,
  seed TEXT,
  techniques_json TEXT,
  aggressiveness TEXT,
  last_test_json TEXT,
  created_at INTEGER NOT NULL DEFAULT (strftime('%s','now'))
);

COMMIT;
PRAGMA foreign_keys = ON;

-- DOWN migration:
-- DROP TABLE IF EXISTS anti_detection_policies;
