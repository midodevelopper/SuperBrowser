-- 0008_create_os_helper_actions.sql
-- UP migration: create os_helper_actions table
PRAGMA foreign_keys = OFF;
BEGIN TRANSACTION;

CREATE TABLE IF NOT EXISTS os_helper_actions (
  id TEXT PRIMARY KEY,
  profile_id TEXT,
  action_type TEXT,
  params_json TEXT,
  original_value TEXT,
  status TEXT,
  created_at INTEGER NOT NULL DEFAULT (strftime('%s','now')),
  updated_at INTEGER NOT NULL DEFAULT (strftime('%s','now')),
  FOREIGN KEY(profile_id) REFERENCES profiles(id) ON DELETE SET NULL
);

COMMIT;
PRAGMA foreign_keys = ON;

-- DOWN migration:
-- DROP TABLE IF EXISTS os_helper_actions;
