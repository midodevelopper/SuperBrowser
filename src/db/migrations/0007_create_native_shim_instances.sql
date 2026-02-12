-- 0007_create_native_shim_instances.sql
-- UP migration: create native_shim_instances table
PRAGMA foreign_keys = OFF;
BEGIN TRANSACTION;

CREATE TABLE IF NOT EXISTS native_shim_instances (
  id TEXT PRIMARY KEY,
  profile_id TEXT,
  shim_port INTEGER,
  shim_pid INTEGER,
  config_json TEXT,
  created_at INTEGER NOT NULL DEFAULT (strftime('%s','now')),
  FOREIGN KEY(profile_id) REFERENCES profiles(id) ON DELETE SET NULL
);

COMMIT;
PRAGMA foreign_keys = ON;

-- DOWN migration:
-- DROP TABLE IF EXISTS native_shim_instances;
