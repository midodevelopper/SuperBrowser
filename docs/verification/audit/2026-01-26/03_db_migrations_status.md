# Database & Migrations Status Report

**Date:** 2026-01-26
**Auditor:** Claude (Opus 4.5) - Read-Only Audit

## 1. Migrations Discovery

**Location:** `src/db/migrations/`

**Total Migrations:** 13

## 2. Migration Files

| Version | File | Table Created |
|---------|------|---------------|
| 0001 | `0001_create_settings.sql` | settings |
| 0002 | `0002_create_profiles.sql` | profiles |
| 0003 | `0003_create_anti_detection_policies.sql` | anti_detection_policies |
| 0004 | `0004_create_run_instances.sql` | run_instances |
| 0005 | `0005_create_tls_profiles.sql` | tls_profiles |
| 0006 | `0006_create_dns_resolvers.sql` | dns_resolvers |
| 0007 | `0007_create_native_shim_instances.sql` | native_shim_instances |
| 0008 | `0008_create_os_helper_actions.sql` | os_helper_actions |
| 0009 | `0009_create_fingerprint_db.sql` | fingerprint_db_entries |
| 0010 | `0010_create_audit_events.sql` | audit_events |
| 0011 | `0011_create_jobs.sql` | jobs |
| 0012 | `0012_create_bookmarks.sql` | bookmarks |
| 0013 | `0013_create_extension_packs.sql` | extension_packs, profile_extension_packs |

## 3. Migration Runner

**File:** `src/db/migration_runner.py`

### Key Functions

```python
def discover_migrations() -> list[MigrationFile]:
    """Discovers *.sql files matching pattern NNNN_*.sql"""

async def run_migrations(...) -> tuple[int, int]:
    """Run all pending migrations with backup"""

async def get_migration_status() -> dict:
    """Get current version and pending migrations"""
```

### Features
- Automatic backup before migrations
- Version tracking in `settings` table
- UP/DOWN migration support
- Handles packaged executables (PyInstaller)

## 4. Database Path Convention

| Platform | Path |
|----------|------|
| Windows | `%ProgramData%\SuperBrowser\data\superbrowser.sqlite` |
| Other | `~/.superbrowser/data/superbrowser.sqlite` |

## 5. Schema Analysis

### Profile Model
```python
class Profile(BaseModel):
    id: str                              # TEXT PRIMARY KEY (UUID)
    name: str                            # TEXT NOT NULL
    group_name: str | None               # TEXT
    tags: list[str] | None               # TEXT (JSON array)
    user_data_dir: str                   # TEXT NOT NULL
    engine_type: str = "playwright"      # TEXT DEFAULT 'playwright'
    config_json: dict | None             # TEXT (JSON)
    anti_detection_policy_id: str | None # TEXT (FK)
    created_at: int                      # INTEGER (unix epoch)
    updated_at: int                      # INTEGER (unix epoch)
```

### AuditEvent Model
```python
class AuditEvent(BaseModel):
    id: str                              # TEXT PRIMARY KEY (UUID)
    ts: int                              # INTEGER (unix epoch)
    event_type: str                      # TEXT NOT NULL
    actor: str                           # TEXT
    profile_id: str | None               # TEXT (FK)
    details_json: dict | None            # TEXT (JSON)
```

## 6. Backup Strategy

- Backups stored in: `%ProgramData%\SuperBrowser\data\backups\`
- Naming: `superbrowser-{timestamp}-pre-migration-{version}.sqlite`
- Retention: 10 most recent backups kept

## Conclusions

1. **13 migrations defined** covering all documented tables
2. **Migration runner is robust** with backup and version tracking
3. **All FKs use TEXT (UUID strings)** - no numeric auto-increment
4. **Timestamps are INTEGER (Unix epoch)** not DATETIME
