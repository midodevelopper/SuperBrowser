-- 0014_create_proxies.sql
-- UP migration: create proxies table
PRAGMA foreign_keys = OFF;
BEGIN TRANSACTION;

CREATE TABLE IF NOT EXISTS proxies (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  type TEXT NOT NULL,  -- http, https, socks4, socks5
  host TEXT NOT NULL,
  port INTEGER NOT NULL,
  username TEXT,
  password TEXT,
  group_name TEXT,
  tags_json TEXT,  -- JSON array
  last_tested INTEGER,
  last_test_result TEXT,
  created_at INTEGER NOT NULL DEFAULT (strftime('%s','now')),
  updated_at INTEGER NOT NULL DEFAULT (strftime('%s','now'))
);

CREATE INDEX IF NOT EXISTS idx_proxies_group ON proxies(group_name);
CREATE INDEX IF NOT EXISTS idx_proxies_type ON proxies(type);

COMMIT;
PRAGMA foreign_keys = ON;

-- DOWN migration:
-- DROP TABLE IF EXISTS proxies;
