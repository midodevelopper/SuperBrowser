-- Migration: 0013_create_extension_packs
-- Create extension_packs table for managing browser extensions
-- M2 milestone

CREATE TABLE IF NOT EXISTS extension_packs (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    description TEXT,
    extensions_json TEXT NOT NULL DEFAULT '[]',  -- JSON array of extension configs
    enabled BOOLEAN DEFAULT TRUE,
    created_at INTEGER NOT NULL DEFAULT (strftime('%s', 'now')),
    updated_at INTEGER NOT NULL DEFAULT (strftime('%s', 'now'))
);

-- Junction table for profiles to extension packs (many-to-many)
CREATE TABLE IF NOT EXISTS profile_extension_packs (
    profile_id TEXT NOT NULL,
    extension_pack_id TEXT NOT NULL,
    enabled BOOLEAN DEFAULT TRUE,
    created_at INTEGER NOT NULL DEFAULT (strftime('%s', 'now')),
    PRIMARY KEY (profile_id, extension_pack_id),
    FOREIGN KEY (profile_id) REFERENCES profiles(id) ON DELETE CASCADE,
    FOREIGN KEY (extension_pack_id) REFERENCES extension_packs(id) ON DELETE CASCADE
);

-- Index for fast lookups
CREATE INDEX IF NOT EXISTS idx_profile_extension_packs_profile ON profile_extension_packs(profile_id);
CREATE INDEX IF NOT EXISTS idx_profile_extension_packs_pack ON profile_extension_packs(extension_pack_id);
