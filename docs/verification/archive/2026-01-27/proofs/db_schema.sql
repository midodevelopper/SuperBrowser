CREATE TABLE settings (
  key TEXT PRIMARY KEY,
  value TEXT
);

CREATE TABLE profiles (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  group_name TEXT,
  tags TEXT,
  user_data_dir TEXT NOT NULL,
  engine_type TEXT NOT NULL,
  config_json TEXT,
  anti_detection_policy_id TEXT,
  tls_profile_id TEXT,
  dns_resolver_id TEXT,
  native_shim_id TEXT,
  os_helper_action_id TEXT,
  created_at INTEGER NOT NULL DEFAULT (strftime('%s','now')),
  updated_at INTEGER NOT NULL DEFAULT (strftime('%s','now'))
);

CREATE TABLE anti_detection_policies (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  enabled INTEGER NOT NULL DEFAULT 0,
  seed TEXT,
  techniques_json TEXT,
  aggressiveness TEXT,
  last_test_json TEXT,
  created_at INTEGER NOT NULL DEFAULT (strftime('%s','now'))
);

CREATE TABLE run_instances (
  id TEXT PRIMARY KEY,
  profile_id TEXT,
  pid INTEGER,
  status TEXT,
  start_ts INTEGER,
  end_ts INTEGER,
  log_path TEXT,
  error_message TEXT,
  FOREIGN KEY(profile_id) REFERENCES profiles(id) ON DELETE SET NULL
);

CREATE TABLE tls_profiles (
  id TEXT PRIMARY KEY,
  name TEXT,
  ja3_config_json TEXT,
  description TEXT,
  created_at INTEGER NOT NULL DEFAULT (strftime('%s','now'))
);

CREATE TABLE dns_resolvers (
  id TEXT PRIMARY KEY,
  name TEXT,
  resolver_json TEXT,
  created_at INTEGER NOT NULL DEFAULT (strftime('%s','now'))
);

CREATE TABLE native_shim_instances (
  id TEXT PRIMARY KEY,
  profile_id TEXT,
  shim_port INTEGER,
  shim_pid INTEGER,
  config_json TEXT,
  created_at INTEGER NOT NULL DEFAULT (strftime('%s','now')),
  FOREIGN KEY(profile_id) REFERENCES profiles(id) ON DELETE SET NULL
);

CREATE TABLE os_helper_actions (
  id TEXT PRIMARY KEY,
  profile_id TEXT,
  action_type TEXT,
  params_json TEXT,
  original_value TEXT,
  status TEXT,
  created_at INTEGER NOT NULL DEFAULT (strftime('%s','now')),
  updated_at INTEGER NOT NULL DEFAULT (strftime('%s','now')),
  FOREIGN KEY(profile_id) REFERENCES profiles(id) ON DELETE SET NULL
);

CREATE TABLE fingerprint_db_entries (
  id TEXT PRIMARY KEY,
  platform TEXT,
  location_hint TEXT,
  fingerprint_json TEXT,
  source TEXT,
  created_at INTEGER NOT NULL DEFAULT (strftime('%s','now'))
);

CREATE TABLE audit_events (
  id TEXT PRIMARY KEY,
  ts INTEGER NOT NULL DEFAULT (strftime('%s','now')),
  event_type TEXT NOT NULL,
  actor TEXT,
  profile_id TEXT,
  details_json TEXT,
  FOREIGN KEY(profile_id) REFERENCES profiles(id) ON DELETE SET NULL
);

CREATE TABLE jobs (
  id TEXT PRIMARY KEY,
  type TEXT,
  status TEXT,
  meta_json TEXT,
  created_at INTEGER NOT NULL DEFAULT (strftime('%s','now')),
  updated_at INTEGER NOT NULL DEFAULT (strftime('%s','now'))
);

CREATE TABLE bookmarks (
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

CREATE TABLE extension_packs (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    description TEXT,
    extensions_json TEXT NOT NULL DEFAULT '[]',  -- JSON array of extension configs
    enabled BOOLEAN DEFAULT TRUE,
    created_at INTEGER NOT NULL DEFAULT (strftime('%s', 'now')),
    updated_at INTEGER NOT NULL DEFAULT (strftime('%s', 'now'))
);

CREATE TABLE profile_extension_packs (
    profile_id TEXT NOT NULL,
    extension_pack_id TEXT NOT NULL,
    enabled BOOLEAN DEFAULT TRUE,
    created_at INTEGER NOT NULL DEFAULT (strftime('%s', 'now')),
    PRIMARY KEY (profile_id, extension_pack_id),
    FOREIGN KEY (profile_id) REFERENCES profiles(id) ON DELETE CASCADE,
    FOREIGN KEY (extension_pack_id) REFERENCES extension_packs(id) ON DELETE CASCADE
);

CREATE INDEX idx_profiles_name ON profiles(name);

CREATE INDEX idx_profiles_group ON profiles(group_name);

CREATE INDEX idx_runs_profile ON run_instances(profile_id);

CREATE INDEX idx_audit_ts ON audit_events(ts);

CREATE INDEX idx_audit_profile ON audit_events(profile_id);

CREATE INDEX idx_bookmarks_profile_id ON bookmarks(profile_id);

CREATE INDEX idx_bookmarks_folder ON bookmarks(profile_id, folder);

CREATE INDEX idx_profile_extension_packs_profile ON profile_extension_packs(profile_id);

CREATE INDEX idx_profile_extension_packs_pack ON profile_extension_packs(extension_pack_id);

