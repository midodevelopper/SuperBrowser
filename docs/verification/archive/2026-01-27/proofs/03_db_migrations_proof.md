# Database Migrations Proof

**Date:** 2026-01-26
**Auditor:** Claude (Opus 4.5) - Deep Evidence Collector

## 1. Migration Runner Location

### Discovery Command
```bash
rg -n "apply_migrations|migrate|migration" src/
```

**Location:** `src/db/migration_runner.py`

### Key Functions
- `run_migrations()` - Main entry point (line 240)
- `discover_migrations()` - Finds SQL files (line 75)
- `apply_migration()` - Applies single migration (line 201)
- `get_migration_status()` - Status check (line 322)

## 2. Migration Files

**Location:** `src/db/migrations/`
**Count:** 13 SQL files

```
0001_create_settings.sql
0002_create_profiles.sql
0003_create_anti_detection_policies.sql
0004_create_run_instances.sql
0005_create_tls_profiles.sql
0006_create_dns_resolvers.sql
0007_create_native_shim_instances.sql
0008_create_os_helper_actions.sql
0009_create_fingerprint_db.sql
0010_create_audit_events.sql
0011_create_jobs.sql
0012_create_bookmarks.sql
0013_create_extension_packs.sql
```

## 3. Database Path

**Production Path:** `C:\ProgramData\SuperBrowser\data\superbrowser.sqlite`

**Evidence from code (repository.py:34):**
```python
program_data = os.environ.get("ProgramData", "C:\\ProgramData")
db_path = Path(program_data) / "SuperBrowser" / "data" / "superbrowser.sqlite"
```

## 4. Current Schema Version

### Query
```python
cursor.execute("SELECT key, value FROM settings WHERE key='schema_version'")
```

### Result
```
('schema_version', '13')
```

**All 13 migrations applied successfully.**

## 5. Tables Created

### Query
```python
cursor.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
```

### Result (14 tables)
```
anti_detection_policies
audit_events
bookmarks
dns_resolvers
extension_packs
fingerprint_db_entries
jobs
native_shim_instances
os_helper_actions
profile_extension_packs
profiles
run_instances
settings
tls_profiles
```

## 6. Migration Behavior Evidence

### Startup Logs
```json
{"current_version": 13, "event": "migration_check_starting", "level": "info"}
{"current_version": 13, "event": "no_pending_migrations", "level": "info"}
{"event": "database_migrations_complete", "level": "info"}
```

### Migration Features
- **Automatic backup** before migrations (migration_runner.py:109-149)
- **UP/DOWN sections** in SQL files (split by `-- DOWN migration:`)
- **Version tracking** in settings table
- **Transaction safety** - each migration in transaction

## 7. Schema Dump

Full schema saved to: `reports_next/db_schema.sql`

### Sample Table Schema
```sql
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
```

## Conclusions

1. **Migration runner is functional** - `src/db/migration_runner.py`
2. **13 migrations defined** - all SQL files present
3. **Schema version 13** - all migrations applied
4. **14 tables created** - matches expected from migrations
5. **Automatic on startup** - runs via FastAPI lifespan event
6. **Backup support** - creates backup before destructive migrations
7. **Full schema dumped** to `db_schema.sql`
