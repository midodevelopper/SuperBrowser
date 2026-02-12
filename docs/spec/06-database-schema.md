# 6. Database Schema

## 6.1 Overview

| Aspect | Value |
|--------|-------|
| Database | SQLite |
| File Path | `%ProgramData%\SuperBrowser\data\superbrowser.sqlite` |
| Schema Version | 13 (as of M2) |
| Migration System | Custom SQL-based with version tracking |

---

## 6.2 Tables

### Core Tables

| Table | Purpose | Migration |
|-------|---------|-----------|
| `settings` | Key-value configuration, schema version | 0001 |
| `profiles` | Browser profile metadata | 0002 |
| `run_instances` | Active/historical browser sessions | 0004 |
| `audit_events` | Audit trail | 0010 |
| `jobs` | Background job queue | 0011 |

### Anti-Detection Tables

| Table | Purpose | Migration |
|-------|---------|-----------|
| `anti_detection_policies` | Fingerprint policies | 0003 |
| `tls_profiles` | TLS/JA3 configurations | 0005 |
| `dns_resolvers` | DNS resolver configs | 0006 |
| `fingerprint_db_entries` | Fingerprint database | 0009 |

### Native Helper Tables

| Table | Purpose | Migration |
|-------|---------|-----------|
| `native_shim_instances` | NativeShim endpoint tracking | 0007 |
| `os_helper_actions` | OSHelper action log + rollback | 0008 |

### Feature Tables

| Table | Purpose | Migration |
|-------|---------|-----------|
| `bookmarks` | Profile bookmarks | 0012 |
| `extension_packs` | Extension pack definitions | 0013 |
| `profile_extension_packs` | Profile-to-pack associations | 0013 |

---

## 6.3 Key Schemas

### profiles

```sql
CREATE TABLE profiles (
    id TEXT PRIMARY KEY,                    -- UUID
    name TEXT NOT NULL,
    group_name TEXT,
    tags TEXT,                              -- JSON array
    user_data_dir TEXT NOT NULL,
    engine_type TEXT DEFAULT 'playwright',
    config_json TEXT,                       -- JSON object
    anti_detection_policy_id TEXT,          -- FK
    tls_profile_id TEXT,                    -- FK
    dns_resolver_id TEXT,                   -- FK
    native_shim_id TEXT,                    -- FK
    os_helper_action_id TEXT,               -- FK
    created_at INTEGER NOT NULL,            -- Unix epoch
    updated_at INTEGER NOT NULL             -- Unix epoch
);
```

### run_instances

```sql
CREATE TABLE run_instances (
    id TEXT PRIMARY KEY,                    -- UUID
    profile_id TEXT NOT NULL,               -- FK to profiles
    pid INTEGER,
    status TEXT DEFAULT 'STARTING',         -- STARTING, RUNNING, STOPPED, FAILED
    start_ts INTEGER NOT NULL,              -- Unix epoch
    end_ts INTEGER,
    log_path TEXT,
    error_message TEXT,
    FOREIGN KEY (profile_id) REFERENCES profiles(id) ON DELETE CASCADE
);
```

### anti_detection_policies

```sql
CREATE TABLE anti_detection_policies (
    id TEXT PRIMARY KEY,                    -- UUID
    name TEXT NOT NULL UNIQUE,
    enabled BOOLEAN DEFAULT FALSE,
    seed TEXT,
    techniques TEXT,                        -- JSON object
    aggressiveness TEXT DEFAULT 'balanced', -- qa, balanced, aggressive
    last_test TEXT,                         -- JSON object
    created_at INTEGER NOT NULL
);
```

### audit_events

```sql
CREATE TABLE audit_events (
    id TEXT PRIMARY KEY,                    -- UUID
    ts INTEGER NOT NULL,                    -- Unix epoch
    event_type TEXT NOT NULL,
    actor TEXT,                             -- cli, api, user, system
    profile_id TEXT,                        -- FK (nullable)
    details_json TEXT                       -- JSON object
);
```

---

## 6.4 Migration Strategy

### Automatic Backups
- Backup created before every migration
- Location: `%ProgramData%\SuperBrowser\data\backups\`
- Naming: `superbrowser-{timestamp}-pre-migration-{version}.sqlite`
- Retention: Last 10 backups

### Migration Files
- Location: `src/db/migrations/`
- Format: `NNNN_description.sql`
- Version tracking: `settings` table (`schema_version` key)

### Running Migrations
```python
from src.db.migration_runner import run_migrations
await run_migrations()  # Runs all pending migrations
```

---

## 6.5 Indexes

| Table | Index | Columns |
|-------|-------|---------|
| profiles | `idx_profiles_group` | `group_name` |
| run_instances | `idx_run_profile` | `profile_id` |
| run_instances | `idx_run_status` | `status` |
| audit_events | `idx_audit_ts` | `ts` |
| audit_events | `idx_audit_profile` | `profile_id` |
| bookmarks | `idx_bookmarks_profile` | `profile_id` |

---

*See [Migration Runner](../db/migration-runner.md) for detailed migration system documentation.*
