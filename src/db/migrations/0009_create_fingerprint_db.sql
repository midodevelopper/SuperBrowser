-- 0009_create_fingerprint_db.sql
-- UP migration: create fingerprint_db_entries table
PRAGMA foreign_keys = OFF;
BEGIN TRANSACTION;

CREATE TABLE IF NOT EXISTS fingerprint_db_entries (
  id TEXT PRIMARY KEY,
  platform TEXT,
  location_hint TEXT,
  fingerprint_json TEXT,
  source TEXT,
  created_at INTEGER NOT NULL DEFAULT (strftime('%s','now'))
);

COMMIT;
PRAGMA foreign_keys = ON;

-- DOWN migration:
-- DROP TABLE IF EXISTS fingerprint_db_entries;
