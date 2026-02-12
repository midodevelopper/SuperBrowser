-- 0016_create_browser_logs.sql
-- UP migration: create browser_logs table for F12 DevTools logs
PRAGMA foreign_keys = OFF;
BEGIN TRANSACTION;

-- Browser logs table - stores console, network, errors, navigation events
CREATE TABLE IF NOT EXISTS browser_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id TEXT NOT NULL,
    profile_id TEXT,
    ts INTEGER NOT NULL,
    log_type TEXT NOT NULL,  -- 'console', 'network', 'error', 'navigation', 'request', 'response'
    level TEXT,              -- For console: 'log', 'info', 'warn', 'error', 'debug'
    message TEXT,
    url TEXT,
    method TEXT,             -- For network: GET, POST, etc.
    status_code INTEGER,     -- For network responses
    resource_type TEXT,      -- For network: document, script, xhr, fetch, etc.
    duration_ms INTEGER,     -- For network: request duration
    size_bytes INTEGER,      -- For network: response size
    details_json TEXT,       -- Additional details as JSON
    FOREIGN KEY(run_id) REFERENCES run_instances(id) ON DELETE CASCADE,
    FOREIGN KEY(profile_id) REFERENCES profiles(id) ON DELETE SET NULL
);

-- Indexes for efficient querying
CREATE INDEX IF NOT EXISTS idx_browser_logs_run_id ON browser_logs(run_id);
CREATE INDEX IF NOT EXISTS idx_browser_logs_profile_id ON browser_logs(profile_id);
CREATE INDEX IF NOT EXISTS idx_browser_logs_ts ON browser_logs(ts);
CREATE INDEX IF NOT EXISTS idx_browser_logs_type ON browser_logs(log_type);
CREATE INDEX IF NOT EXISTS idx_browser_logs_level ON browser_logs(level);
CREATE INDEX IF NOT EXISTS idx_browser_logs_run_type ON browser_logs(run_id, log_type);

COMMIT;
PRAGMA foreign_keys = ON;

-- DOWN migration:
-- DROP INDEX IF EXISTS idx_browser_logs_run_type;
-- DROP INDEX IF EXISTS idx_browser_logs_level;
-- DROP INDEX IF EXISTS idx_browser_logs_type;
-- DROP INDEX IF EXISTS idx_browser_logs_ts;
-- DROP INDEX IF EXISTS idx_browser_logs_profile_id;
-- DROP INDEX IF EXISTS idx_browser_logs_run_id;
-- DROP TABLE IF EXISTS browser_logs;
