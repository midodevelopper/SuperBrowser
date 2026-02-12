-- Migration: Add lifecycle event triggers and performance indexes
-- Version: 20

PRAGMA foreign_keys = OFF;
BEGIN TRANSACTION;

-- ============================================================================
-- Ensure profile_lifecycle_events table exists (created in 0019, but safe check)
-- ============================================================================
CREATE TABLE IF NOT EXISTS profile_lifecycle_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts INTEGER NOT NULL,
    profile_id TEXT NOT NULL,
    event_type TEXT NOT NULL,
    event_category TEXT NOT NULL,
    severity TEXT DEFAULT 'info',
    description TEXT,
    previous_value TEXT,
    new_value TEXT,
    run_id TEXT,
    browser_pid INTEGER,
    exit_code INTEGER,
    crash_reason TEXT,
    details_json TEXT
);

-- ============================================================================
-- Add triggers to populate lifecycle events from run_instances changes
-- ============================================================================

-- Trigger: When a new run instance is created, log 'start' lifecycle event
DROP TRIGGER IF EXISTS trg_run_insert_lifecycle;
CREATE TRIGGER trg_run_insert_lifecycle
AFTER INSERT ON run_instances
WHEN NEW.profile_id IS NOT NULL
BEGIN
    INSERT INTO profile_lifecycle_events (
        ts, profile_id, event_type, event_category, severity, run_id, browser_pid
    ) VALUES (
        CAST(strftime('%s', 'now') AS INTEGER) * 1000,
        NEW.profile_id,
        'start',
        'lifecycle',
        'info',
        NEW.id,
        NEW.pid
    );
END;

-- Trigger: When run_instance status changes to stopped/failed, log lifecycle event
DROP TRIGGER IF EXISTS trg_run_status_change_lifecycle;
CREATE TRIGGER trg_run_status_change_lifecycle
AFTER UPDATE OF status ON run_instances
WHEN NEW.status IN ('stopped', 'STOPPED', 'failed', 'FAILED')
     AND OLD.status != NEW.status
     AND NEW.profile_id IS NOT NULL
BEGIN
    INSERT INTO profile_lifecycle_events (
        ts, profile_id, event_type, event_category, severity, run_id, exit_code, crash_reason
    ) VALUES (
        CAST(strftime('%s', 'now') AS INTEGER) * 1000,
        NEW.profile_id,
        CASE
            WHEN LOWER(NEW.status) = 'failed' THEN 'stop_failed'
            ELSE 'stop'
        END,
        'lifecycle',
        CASE
            WHEN LOWER(NEW.status) = 'failed' THEN 'error'
            ELSE 'info'
        END,
        NEW.id,
        NULL,
        NEW.error_message
    );
END;

-- ============================================================================
-- Add performance indexes for correlation lookups
-- ============================================================================

-- Index on gui_logs.correlation_id for fast correlation queries
CREATE INDEX IF NOT EXISTS idx_gui_logs_correlation
ON gui_logs(correlation_id)
WHERE correlation_id IS NOT NULL;

-- Index on gui_logs.profile_id for profile-based queries
CREATE INDEX IF NOT EXISTS idx_gui_logs_profile
ON gui_logs(profile_id)
WHERE profile_id IS NOT NULL;

-- Index on gui_logs.ts for time-based queries
CREATE INDEX IF NOT EXISTS idx_gui_logs_ts_desc
ON gui_logs(ts DESC);

-- Index on api_request_logs.ts for time-based queries
CREATE INDEX IF NOT EXISTS idx_api_request_logs_ts
ON api_request_logs(ts DESC);

-- Index on api_request_logs.correlation_id
CREATE INDEX IF NOT EXISTS idx_api_request_logs_correlation
ON api_request_logs(correlation_id)
WHERE correlation_id IS NOT NULL;

-- Index on browser_logs.correlation_id
CREATE INDEX IF NOT EXISTS idx_browser_logs_correlation
ON browser_logs(correlation_id)
WHERE correlation_id IS NOT NULL;

-- Index on error_summaries.error_hash for fast hash lookups
CREATE INDEX IF NOT EXISTS idx_error_summaries_hash
ON error_summaries(error_hash);

COMMIT;
PRAGMA foreign_keys = ON;

-- ============================================================================
-- Backfill: Create lifecycle events for existing run_instances
-- ============================================================================

-- Insert start events for all existing run_instances (one-time backfill)
INSERT OR IGNORE INTO profile_lifecycle_events (
    ts, profile_id, event_type, event_category, severity, run_id, browser_pid
)
SELECT
    start_ts * 1000,  -- Convert seconds to milliseconds
    profile_id,
    'start',
    'lifecycle',
    'info',
    id,
    pid
FROM run_instances
WHERE profile_id IS NOT NULL
  AND id NOT IN (
      SELECT run_id FROM profile_lifecycle_events WHERE event_type = 'start' AND run_id IS NOT NULL
  );

-- Insert stop events for all existing completed run_instances
INSERT OR IGNORE INTO profile_lifecycle_events (
    ts, profile_id, event_type, event_category, severity, run_id, crash_reason
)
SELECT
    COALESCE(end_ts, start_ts) * 1000,  -- Convert seconds to milliseconds
    profile_id,
    CASE
        WHEN LOWER(status) IN ('failed', 'crashed') THEN 'stop_failed'
        ELSE 'stop'
    END,
    'lifecycle',
    CASE
        WHEN LOWER(status) IN ('failed', 'crashed') THEN 'error'
        ELSE 'info'
    END,
    id,
    error_message
FROM run_instances
WHERE profile_id IS NOT NULL
  AND LOWER(status) IN ('stopped', 'failed', 'crashed')
  AND id NOT IN (
      SELECT run_id FROM profile_lifecycle_events WHERE event_type IN ('stop', 'stop_failed') AND run_id IS NOT NULL
  );

-- DOWN migration:
-- DROP TRIGGER IF EXISTS trg_run_insert_lifecycle;
-- DROP TRIGGER IF EXISTS trg_run_status_change_lifecycle;
-- DROP INDEX IF EXISTS idx_gui_logs_correlation;
-- DROP INDEX IF EXISTS idx_gui_logs_profile;
-- DROP INDEX IF EXISTS idx_gui_logs_ts_desc;
-- DROP INDEX IF EXISTS idx_api_request_logs_ts;
-- DROP INDEX IF EXISTS idx_api_request_logs_correlation;
-- DROP INDEX IF EXISTS idx_browser_logs_correlation;
-- DROP INDEX IF EXISTS idx_error_summaries_hash;
