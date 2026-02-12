-- 0005_create_tls_profiles.sql
-- UP migration: create tls_profiles table
PRAGMA foreign_keys = OFF;
BEGIN TRANSACTION;

CREATE TABLE IF NOT EXISTS tls_profiles (
  id TEXT PRIMARY KEY,
  name TEXT,
  ja3_config_json TEXT,
  description TEXT,
  created_at INTEGER NOT NULL DEFAULT (strftime('%s','now'))
);

COMMIT;
PRAGMA foreign_keys = ON;

-- DOWN migration:
-- DROP TABLE IF EXISTS tls_profiles;
