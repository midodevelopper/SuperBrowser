-- 0021_create_fingerprint_tests.sql
-- UP migration: create fingerprint_tests table for storing profile fingerprint test results
PRAGMA foreign_keys = OFF;
BEGIN TRANSACTION;

CREATE TABLE IF NOT EXISTS fingerprint_tests (
  id TEXT PRIMARY KEY,
  profile_id TEXT NOT NULL,
  test_url TEXT NOT NULL,
  tested_at INTEGER NOT NULL DEFAULT (strftime('%s','now')),
  total_tests INTEGER NOT NULL DEFAULT 0,
  passed INTEGER NOT NULL DEFAULT 0,
  failed INTEGER NOT NULL DEFAULT 0,
  pass_rate REAL NOT NULL DEFAULT 0.0,
  script_loaded INTEGER NOT NULL DEFAULT 0,
  navigator_overridden INTEGER NOT NULL DEFAULT 0,
  webgl_poisoned INTEGER NOT NULL DEFAULT 0,
  canvas_protected INTEGER NOT NULL DEFAULT 0,
  audio_protected INTEGER NOT NULL DEFAULT 0,
  media_protected INTEGER NOT NULL DEFAULT 0,
  results_json TEXT,
  error TEXT,
  FOREIGN KEY(profile_id) REFERENCES profiles(id) ON DELETE CASCADE
);

-- Index for querying by profile
CREATE INDEX IF NOT EXISTS idx_fingerprint_tests_profile ON fingerprint_tests(profile_id);

-- Index for querying by timestamp
CREATE INDEX IF NOT EXISTS idx_fingerprint_tests_ts ON fingerprint_tests(tested_at);

-- Index for querying by profile and timestamp (most recent tests)
CREATE INDEX IF NOT EXISTS idx_fingerprint_tests_profile_ts ON fingerprint_tests(profile_id, tested_at DESC);

COMMIT;
PRAGMA foreign_keys = ON;

-- DOWN migration:
-- DROP INDEX IF EXISTS idx_fingerprint_tests_profile_ts;
-- DROP INDEX IF EXISTS idx_fingerprint_tests_ts;
-- DROP INDEX IF EXISTS idx_fingerprint_tests_profile;
-- DROP TABLE IF EXISTS fingerprint_tests;
