-- 0002_create_profiles.sql
-- UP migration: create profiles table and initial indices
PRAGMA foreign_keys = OFF;
BEGIN TRANSACTION;

CREATE TABLE IF NOT EXISTS profiles (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  group_name TEXT,
  tags TEXT,
  user_data_dir TEXT NOT NULL,
  engine_type TEXT NOT NULL,
  config_json TEXT,
  anti_detection_policy_id TEXT,
  tls_profile_id TEXT,
  dns_resolver_id TEXT,
  native_shim_id TEXT,
  os_helper_action_id TEXT,
  created_at INTEGER NOT NULL DEFAULT (strftime('%s','now')),
  updated_at INTEGER NOT NULL DEFAULT (strftime('%s','now'))
);

CREATE INDEX IF NOT EXISTS idx_profiles_name ON profiles(name);
CREATE INDEX IF NOT EXISTS idx_profiles_group ON profiles(group_name);

COMMIT;
PRAGMA foreign_keys = ON;

-- DOWN migration:
-- DROP INDEX IF EXISTS idx_profiles_group;
-- DROP INDEX IF EXISTS idx_profiles_name;
-- DROP TABLE IF EXISTS profiles;
