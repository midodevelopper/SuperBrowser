-- 0001_create_settings.sql
-- UP migration: create settings table
PRAGMA foreign_keys = OFF;
BEGIN TRANSACTION;

CREATE TABLE IF NOT EXISTS settings (
  key TEXT PRIMARY KEY,
  value TEXT
);

-- Insert initial schema_version = 1
INSERT OR IGNORE INTO settings (key, value) VALUES ('schema_version', '1');

-- Insert default settings
INSERT OR IGNORE INTO settings (key, value) VALUES ('max_concurrent_profiles', '10');
INSERT OR IGNORE INTO settings (key, value) VALUES ('log_retention_days', '30');
INSERT OR IGNORE INTO settings (key, value) VALUES ('audit_retention_days', '365');

COMMIT;
PRAGMA foreign_keys = ON;

-- DOWN migration:
-- DROP TABLE IF EXISTS settings;
