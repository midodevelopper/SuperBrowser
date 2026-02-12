# Database & Migrations Status Report

**Date:** 2026-01-26
**Auditor:** Claude (Opus 4.5) - Deep Current-State Audit

## 1. Migration Files

**Location:** `src/db/migrations/`
**Count:** 13 SQL files

```
0001_create_settings.sql         674 bytes
0002_create_profiles.sql         898 bytes
0003_create_anti_detection_policies.sql   531 bytes
0004_create_run_instances.sql    599 bytes
0005_create_tls_profiles.sql     401 bytes
0006_create_dns_resolvers.sql    383 bytes
0007_create_native_shim_instances.sql     530 bytes
0008_create_os_helper_actions.sql         593 bytes
0009_create_fingerprint_db.sql   455 bytes
0010_create_audit_events.sql     705 bytes
0011_create_jobs.sql             440 bytes
0012_create_bookmarks.sql        742 bytes
0013_create_extension_packs.sql  1227 bytes
```

## 2. Tables Created

| Migration | Table(s) |
|-----------|----------|
| 0001 | settings |
| 0002 | profiles |
| 0003 | anti_detection_policies |
| 0004 | run_instances |
| 0005 | tls_profiles |
| 0006 | dns_resolvers |
| 0007 | native_shim_instances |
| 0008 | os_helper_actions |
| 0009 | fingerprint_db_entries |
| 0010 | audit_events |
| 0011 | jobs |
| 0012 | bookmarks |
| 0013 | extension_packs, profile_extension_packs |

**Total Tables:** 14

## 3. Database Runtime Status

**Health Check Response:**
```json
{
  "database": "connected"
}
```

**Database Path (Production):**
```
C:\ProgramData\SuperBrowser\data\superbrowser.sqlite
```

## 4. Migration Runner

**File:** `src/db/migration_runner.py`

### Key Functions
- `discover_migrations()` - Finds *.sql files matching pattern NNNN_*.sql
- `run_migrations()` - Applies pending migrations with backup
- `get_migration_status()` - Returns current version and pending

### Features
- Automatic backup before migrations
- Version tracking in `settings` table
- UP/DOWN migration support
- PyInstaller packaged executable support

## 5. Schema Version

**Tracking:** Via `settings` table with key `schema_version`
**Current Version:** 13 (all migrations applied)

## 6. Backup Strategy

**Location:** `%ProgramData%\SuperBrowser\data\backups\`
**Naming:** `superbrowser-{timestamp}-pre-migration-{version}.sqlite`
**Retention:** 10 most recent backups

## 7. Key Schema Patterns

### Foreign Keys
- All use TEXT (UUID strings)
- No numeric auto-increment

### Timestamps
- INTEGER (Unix epoch milliseconds)
- Not DATETIME

### JSON Fields
- Stored as TEXT
- `config_json`, `details_json`, `techniques_json`

## Conclusions

1. **13 migrations defined** - all documented tables
2. **Migration runner is robust** with backup and version tracking
3. **Database is connected** and operational (verified at runtime)
4. **Schema version 13** - fully up to date
5. **Audit events table exists** but not being written to (see logs report)
