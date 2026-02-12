-- 0004_create_run_instances.sql
-- UP migration: create run_instances table
PRAGMA foreign_keys = OFF;
BEGIN TRANSACTION;

CREATE TABLE IF NOT EXISTS run_instances (
  id TEXT PRIMARY KEY,
  profile_id TEXT,
  pid INTEGER,
  status TEXT,
  start_ts INTEGER,
  end_ts INTEGER,
  log_path TEXT,
  error_message TEXT,
  FOREIGN KEY(profile_id) REFERENCES profiles(id) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS idx_runs_profile ON run_instances(profile_id);

COMMIT;
PRAGMA foreign_keys = ON;

-- DOWN migration:
-- DROP INDEX IF EXISTS idx_runs_profile;
-- DROP TABLE IF EXISTS run_instances;
