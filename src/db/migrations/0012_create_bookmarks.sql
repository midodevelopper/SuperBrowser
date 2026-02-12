-- Migration: 0012_create_bookmarks
-- Create bookmarks table for bookmark sets per profile
-- M2 milestone

CREATE TABLE IF NOT EXISTS bookmarks (
    id TEXT PRIMARY KEY,
    profile_id TEXT NOT NULL,
    name TEXT NOT NULL,
    url TEXT NOT NULL,
    folder TEXT,
    position INTEGER DEFAULT 0,
    icon_url TEXT,
    created_at INTEGER NOT NULL DEFAULT (strftime('%s', 'now')),
    updated_at INTEGER NOT NULL DEFAULT (strftime('%s', 'now')),
    FOREIGN KEY (profile_id) REFERENCES profiles(id) ON DELETE CASCADE
);

-- Index for profile lookups
CREATE INDEX IF NOT EXISTS idx_bookmarks_profile_id ON bookmarks(profile_id);

-- Index for folder grouping
CREATE INDEX IF NOT EXISTS idx_bookmarks_folder ON bookmarks(profile_id, folder);
