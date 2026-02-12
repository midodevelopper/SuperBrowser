-- Migration: Create GUI logs table for frontend error tracking
-- Version: 17

CREATE TABLE IF NOT EXISTS gui_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts INTEGER NOT NULL,
    level TEXT NOT NULL,  -- 'error', 'warn', 'info', 'debug'
    source TEXT NOT NULL,  -- 'console', 'error', 'unhandledrejection', 'network', 'csp'
    message TEXT NOT NULL,
    stack_trace TEXT,
    url TEXT,
    line_number INTEGER,
    column_number INTEGER,
    user_agent TEXT,
    details_json TEXT
);

-- Index for timestamp queries
CREATE INDEX IF NOT EXISTS idx_gui_logs_ts ON gui_logs(ts DESC);

-- Index for level filtering
CREATE INDEX IF NOT EXISTS idx_gui_logs_level ON gui_logs(level);

-- Index for source filtering
CREATE INDEX IF NOT EXISTS idx_gui_logs_source ON gui_logs(source);
