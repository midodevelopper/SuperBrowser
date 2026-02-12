-- Migration: Enhance logging with correlation IDs, error categories, and error summaries
-- Version: 18

PRAGMA foreign_keys = OFF;
BEGIN TRANSACTION;

-- Add enhanced fields to gui_logs
ALTER TABLE gui_logs ADD COLUMN correlation_id TEXT;
ALTER TABLE gui_logs ADD COLUMN error_category TEXT;  -- 'network', 'validation', 'auth', 'runtime', 'memory', 'render', 'state', 'navigation', 'resource', 'unknown'
ALTER TABLE gui_logs ADD COLUMN error_severity TEXT;  -- 'critical', 'high', 'medium', 'low', 'info'
ALTER TABLE gui_logs ADD COLUMN user_action TEXT;     -- 'click', 'navigation', 'form_submit', etc.
ALTER TABLE gui_logs ADD COLUMN component_name TEXT;
ALTER TABLE gui_logs ADD COLUMN profile_id TEXT;
ALTER TABLE gui_logs ADD COLUMN request_id TEXT;
ALTER TABLE gui_logs ADD COLUMN duration_ms INTEGER;
ALTER TABLE gui_logs ADD COLUMN resolution_hint TEXT;

-- Add correlation_id to browser_logs
ALTER TABLE browser_logs ADD COLUMN correlation_id TEXT;

-- Add correlation_id and request_id to audit_events
ALTER TABLE audit_events ADD COLUMN correlation_id TEXT;
ALTER TABLE audit_events ADD COLUMN request_id TEXT;

-- Create error_summaries table for pattern analysis
CREATE TABLE IF NOT EXISTS error_summaries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    error_hash TEXT NOT NULL UNIQUE,          -- Hash of normalized error message
    error_category TEXT NOT NULL,
    error_severity TEXT NOT NULL,
    first_message TEXT NOT NULL,              -- First occurrence message
    resolution_hint TEXT,
    occurrence_count INTEGER DEFAULT 1,
    first_seen INTEGER NOT NULL,              -- Unix timestamp
    last_seen INTEGER NOT NULL,               -- Unix timestamp
    last_correlation_id TEXT,                 -- Most recent correlation ID
    last_profile_id TEXT,                     -- Most recent profile ID
    is_resolved INTEGER DEFAULT 0,            -- 0 = active, 1 = resolved
    resolved_at INTEGER,
    resolution_notes TEXT,
    affected_components TEXT,                 -- JSON array of component names
    affected_urls TEXT                        -- JSON array of URLs
);

-- Index for error pattern analysis
CREATE INDEX IF NOT EXISTS idx_error_summaries_category ON error_summaries(error_category);
CREATE INDEX IF NOT EXISTS idx_error_summaries_severity ON error_summaries(error_severity);
CREATE INDEX IF NOT EXISTS idx_error_summaries_last_seen ON error_summaries(last_seen DESC);
CREATE INDEX IF NOT EXISTS idx_error_summaries_unresolved ON error_summaries(is_resolved, last_seen DESC);
CREATE INDEX IF NOT EXISTS idx_error_summaries_count ON error_summaries(occurrence_count DESC);

-- Index for correlation ID lookups
CREATE INDEX IF NOT EXISTS idx_gui_logs_correlation ON gui_logs(correlation_id);
CREATE INDEX IF NOT EXISTS idx_gui_logs_error_category ON gui_logs(error_category);
CREATE INDEX IF NOT EXISTS idx_gui_logs_profile ON gui_logs(profile_id);

-- Create API request log table for detailed request/response tracking
CREATE TABLE IF NOT EXISTS api_request_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    request_id TEXT NOT NULL,
    correlation_id TEXT,
    ts INTEGER NOT NULL,
    method TEXT NOT NULL,                     -- GET, POST, PUT, DELETE, etc.
    endpoint TEXT NOT NULL,
    profile_id TEXT,
    status_code INTEGER,
    duration_ms INTEGER,
    request_size INTEGER,
    response_size INTEGER,
    error_message TEXT,
    error_category TEXT,
    client_ip TEXT DEFAULT '127.0.0.1',
    user_agent TEXT,
    request_headers_json TEXT,
    response_headers_json TEXT,
    FOREIGN KEY(profile_id) REFERENCES profiles(id) ON DELETE SET NULL
);

-- Indexes for API request analysis
CREATE INDEX IF NOT EXISTS idx_api_logs_ts ON api_request_logs(ts DESC);
CREATE INDEX IF NOT EXISTS idx_api_logs_endpoint ON api_request_logs(endpoint);
CREATE INDEX IF NOT EXISTS idx_api_logs_status ON api_request_logs(status_code);
CREATE INDEX IF NOT EXISTS idx_api_logs_duration ON api_request_logs(duration_ms DESC);
CREATE INDEX IF NOT EXISTS idx_api_logs_correlation ON api_request_logs(correlation_id);
CREATE INDEX IF NOT EXISTS idx_api_logs_request_id ON api_request_logs(request_id);
CREATE INDEX IF NOT EXISTS idx_api_logs_errors ON api_request_logs(status_code) WHERE status_code >= 400;

COMMIT;
PRAGMA foreign_keys = ON;

-- DOWN migration:
-- ALTER TABLE gui_logs DROP COLUMN correlation_id;
-- ALTER TABLE gui_logs DROP COLUMN error_category;
-- ALTER TABLE gui_logs DROP COLUMN error_severity;
-- ALTER TABLE gui_logs DROP COLUMN user_action;
-- ALTER TABLE gui_logs DROP COLUMN component_name;
-- ALTER TABLE gui_logs DROP COLUMN profile_id;
-- ALTER TABLE gui_logs DROP COLUMN request_id;
-- ALTER TABLE gui_logs DROP COLUMN duration_ms;
-- ALTER TABLE gui_logs DROP COLUMN resolution_hint;
-- ALTER TABLE browser_logs DROP COLUMN correlation_id;
-- ALTER TABLE audit_events DROP COLUMN correlation_id;
-- ALTER TABLE audit_events DROP COLUMN request_id;
-- DROP TABLE IF EXISTS error_summaries;
-- DROP TABLE IF EXISTS api_request_logs;
