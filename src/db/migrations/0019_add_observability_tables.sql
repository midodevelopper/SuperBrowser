-- Migration: Add observability tables for comprehensive monitoring
-- Version: 19

PRAGMA foreign_keys = OFF;
BEGIN TRANSACTION;

-- ============================================================================
-- Performance Metrics Table
-- ============================================================================
CREATE TABLE IF NOT EXISTS performance_metrics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts INTEGER NOT NULL,                      -- Unix timestamp in ms
    metric_type TEXT NOT NULL,                -- 'page_load', 'api_latency', 'render_time', 'memory', 'fps'
    metric_name TEXT NOT NULL,                -- Specific metric name
    value REAL NOT NULL,                      -- Metric value
    unit TEXT NOT NULL,                       -- 'ms', 'bytes', 'percent', 'fps'
    source TEXT,                              -- 'gui', 'engine', 'browser'
    profile_id TEXT,
    correlation_id TEXT,
    page_url TEXT,
    component_name TEXT,
    details_json TEXT,
    FOREIGN KEY(profile_id) REFERENCES profiles(id) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS idx_perf_ts ON performance_metrics(ts DESC);
CREATE INDEX IF NOT EXISTS idx_perf_type ON performance_metrics(metric_type);
CREATE INDEX IF NOT EXISTS idx_perf_name ON performance_metrics(metric_name);
CREATE INDEX IF NOT EXISTS idx_perf_profile ON performance_metrics(profile_id);

-- ============================================================================
-- Profile Lifecycle Events Table
-- ============================================================================
CREATE TABLE IF NOT EXISTS profile_lifecycle_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts INTEGER NOT NULL,                      -- Unix timestamp in ms
    profile_id TEXT NOT NULL,
    event_type TEXT NOT NULL,                 -- 'start', 'stop', 'crash', 'config_change', 'extension_load', etc.
    event_category TEXT NOT NULL,             -- 'lifecycle', 'config', 'extension', 'browser', 'network'
    severity TEXT DEFAULT 'info',             -- 'info', 'warning', 'error', 'critical'
    description TEXT,
    previous_value TEXT,                      -- For config changes
    new_value TEXT,                           -- For config changes
    run_id TEXT,
    browser_pid INTEGER,
    exit_code INTEGER,                        -- For crash/stop events
    crash_reason TEXT,                        -- For crash events
    details_json TEXT,
    FOREIGN KEY(profile_id) REFERENCES profiles(id) ON DELETE CASCADE,
    FOREIGN KEY(run_id) REFERENCES run_instances(id) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS idx_lifecycle_ts ON profile_lifecycle_events(ts DESC);
CREATE INDEX IF NOT EXISTS idx_lifecycle_profile ON profile_lifecycle_events(profile_id);
CREATE INDEX IF NOT EXISTS idx_lifecycle_type ON profile_lifecycle_events(event_type);
CREATE INDEX IF NOT EXISTS idx_lifecycle_severity ON profile_lifecycle_events(severity);
CREATE INDEX IF NOT EXISTS idx_lifecycle_run ON profile_lifecycle_events(run_id);

-- ============================================================================
-- System Health Metrics Table
-- ============================================================================
CREATE TABLE IF NOT EXISTS system_health_metrics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts INTEGER NOT NULL,                      -- Unix timestamp in ms
    metric_type TEXT NOT NULL,                -- 'engine', 'database', 'system'
    cpu_percent REAL,
    memory_used_bytes INTEGER,
    memory_total_bytes INTEGER,
    memory_percent REAL,
    disk_used_bytes INTEGER,
    disk_total_bytes INTEGER,
    active_profiles INTEGER,
    active_connections INTEGER,
    db_size_bytes INTEGER,
    db_query_count INTEGER,
    db_avg_query_ms REAL,
    uptime_seconds INTEGER,
    error_count_last_hour INTEGER,
    details_json TEXT
);

CREATE INDEX IF NOT EXISTS idx_health_ts ON system_health_metrics(ts DESC);
CREATE INDEX IF NOT EXISTS idx_health_type ON system_health_metrics(metric_type);

-- ============================================================================
-- API Request Metrics (Aggregated)
-- ============================================================================
CREATE TABLE IF NOT EXISTS api_metrics_hourly (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    hour_ts INTEGER NOT NULL,                 -- Hour timestamp (rounded to hour)
    endpoint TEXT NOT NULL,
    method TEXT NOT NULL,
    request_count INTEGER DEFAULT 0,
    success_count INTEGER DEFAULT 0,
    error_count INTEGER DEFAULT 0,
    avg_latency_ms REAL,
    p50_latency_ms REAL,
    p95_latency_ms REAL,
    p99_latency_ms REAL,
    max_latency_ms REAL,
    total_request_bytes INTEGER DEFAULT 0,
    total_response_bytes INTEGER DEFAULT 0,
    UNIQUE(hour_ts, endpoint, method)
);

CREATE INDEX IF NOT EXISTS idx_api_metrics_hour ON api_metrics_hourly(hour_ts DESC);
CREATE INDEX IF NOT EXISTS idx_api_metrics_endpoint ON api_metrics_hourly(endpoint);

-- ============================================================================
-- User Session Tracking
-- ============================================================================
CREATE TABLE IF NOT EXISTS user_sessions (
    id TEXT PRIMARY KEY,                      -- Session/Correlation ID
    started_at INTEGER NOT NULL,
    ended_at INTEGER,
    duration_seconds INTEGER,
    page_views INTEGER DEFAULT 0,
    actions_count INTEGER DEFAULT 0,
    errors_count INTEGER DEFAULT 0,
    profiles_started INTEGER DEFAULT 0,
    profiles_stopped INTEGER DEFAULT 0,
    last_page TEXT,
    last_action TEXT,
    user_agent TEXT,
    is_active INTEGER DEFAULT 1
);

CREATE INDEX IF NOT EXISTS idx_sessions_started ON user_sessions(started_at DESC);
CREATE INDEX IF NOT EXISTS idx_sessions_active ON user_sessions(is_active);

-- ============================================================================
-- Feature Usage Tracking
-- ============================================================================
CREATE TABLE IF NOT EXISTS feature_usage (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts INTEGER NOT NULL,
    feature_name TEXT NOT NULL,               -- e.g., 'fingerprint_randomize', 'cookie_export', 'bulk_start'
    feature_category TEXT NOT NULL,           -- 'profile', 'session', 'settings', 'anti_detect'
    action TEXT NOT NULL,                     -- 'used', 'success', 'failure'
    profile_id TEXT,
    session_id TEXT,
    duration_ms INTEGER,
    details_json TEXT,
    FOREIGN KEY(profile_id) REFERENCES profiles(id) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS idx_feature_ts ON feature_usage(ts DESC);
CREATE INDEX IF NOT EXISTS idx_feature_name ON feature_usage(feature_name);
CREATE INDEX IF NOT EXISTS idx_feature_category ON feature_usage(feature_category);

COMMIT;
PRAGMA foreign_keys = ON;

-- DOWN migration:
-- DROP TABLE IF EXISTS feature_usage;
-- DROP TABLE IF EXISTS user_sessions;
-- DROP TABLE IF EXISTS api_metrics_hourly;
-- DROP TABLE IF EXISTS system_health_metrics;
-- DROP TABLE IF EXISTS profile_lifecycle_events;
-- DROP TABLE IF EXISTS performance_metrics;
