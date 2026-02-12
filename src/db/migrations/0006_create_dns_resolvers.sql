-- 0006_create_dns_resolvers.sql
-- UP migration: create dns_resolvers table
PRAGMA foreign_keys = OFF;
BEGIN TRANSACTION;

CREATE TABLE IF NOT EXISTS dns_resolvers (
  id TEXT PRIMARY KEY,
  name TEXT,
  resolver_json TEXT,
  created_at INTEGER NOT NULL DEFAULT (strftime('%s','now'))
);

COMMIT;
PRAGMA foreign_keys = ON;

-- DOWN migration:
-- DROP TABLE IF EXISTS dns_resolvers;
