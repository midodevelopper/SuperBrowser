# Environment and Configuration Matrix

**Date:** 2026-01-26
**Auditor:** Claude (Opus 4.5) - Deep Evidence Collector

## 1. Environment Variables Search

### Command
```bash
rg -n "os\.environ|getenv" src/
```

### Results
| File | Line | Usage |
|------|------|-------|
| `api/main.py` | 47 | `SB_DEV_TOKEN` |
| `cli/sb.py` | 52 | `SB_DEV_TOKEN` |
| `db/migration_runner.py` | 66 | `ProgramData` |
| `db/repository.py` | 34 | `ProgramData` |
| `db/profile_repository.py` | 25 | `ProgramData` |
| `logging/logger.py` | 29 | `ProgramData` |
| `native_client/os_helper_client.py` | 60 | `ProgramFiles` |

## 2. Environment Variables Matrix

| Variable | Default | Purpose | Used In |
|----------|---------|---------|---------|
| `SB_DEV_TOKEN` | `local-token-placeholder` | API authentication | api/main.py, cli/sb.py |
| `ProgramData` | `C:\ProgramData` | Data storage root | DB, logging |
| `ProgramFiles` | `C:\Program Files` | Native binary location | os_helper_client.py |

## 3. Data Paths Derived from Environment

### Database Path
```python
# db/repository.py:34
program_data = os.environ.get("ProgramData", "C:\\ProgramData")
db_path = Path(program_data) / "SuperBrowser" / "data" / "superbrowser.sqlite"
```
**Default:** `C:\ProgramData\SuperBrowser\data\superbrowser.sqlite`

### Profiles Directory
```python
# db/profile_repository.py:25
program_data = os.environ.get("ProgramData", "C:\\ProgramData")
profiles_dir = Path(program_data) / "SuperBrowser" / "profiles"
```
**Default:** `C:\ProgramData\SuperBrowser\profiles\`

### Logs Directory
```python
# logging/logger.py:29
program_data = os.environ.get("ProgramData", "C:\\ProgramData")
log_dir = Path(program_data) / "SuperBrowser" / "logs"
```
**Default:** `C:\ProgramData\SuperBrowser\logs\`

### Native Binary Path
```python
# native_client/os_helper_client.py:60
Path(os.environ.get("ProgramFiles", "C:\\Program Files")) / "SuperBrowser" / "native" / "os-helper.exe"
```
**Default:** `C:\Program Files\SuperBrowser\native\os-helper.exe`

## 4. Configuration Sources

### Hardcoded Defaults
| Setting | Value | Location |
|---------|-------|----------|
| API Port | 8000 | api/main.py:189 |
| API Host | 127.0.0.1 | api/main.py:188 |
| Max Concurrent | 10 | engine/controller.py:31 |
| Hard Max | 15 | engine/controller.py:32 |
| Schema Version | 13 | migrations |

### Not Configurable via Env
- Concurrency limits
- API port (hardcoded in run_server)
- Database path (uses ProgramData only)
- Log level (hardcoded in setup_logging)

## 5. Authentication

### Token Configuration
```python
# api/main.py:47
DEV_TOKEN = os.environ.get("SB_DEV_TOKEN", "local-token-placeholder")
```

### Token Validation
```python
# Token checked via X-Local-Token header
# See api/main.py middleware
```

**Security Note:** Default token is `local-token-placeholder` - insecure for non-local deployments.

## 6. Recommended Environment for Production

```bash
# Required
$env:SB_DEV_TOKEN="<secure-random-token>"

# Optional (Windows defaults)
$env:ProgramData="C:\ProgramData"
$env:ProgramFiles="C:\Program Files"
```

## 7. Missing Environment Variables

The following would be useful but are NOT implemented:

| Variable | Purpose | Status |
|----------|---------|--------|
| `SB_HOST` | API bind address | NOT USED |
| `SB_PORT` | API port | NOT USED |
| `SB_DB_PATH` | Custom DB path | NOT USED |
| `SB_LOG_LEVEL` | Log verbosity | NOT USED |
| `SB_MAX_CONCURRENT` | Concurrency limit | NOT USED |

## 8. Configuration File Support

### Checked for Config Files
- No `.env` file support
- No `config.yaml` support
- No `config.json` support

**All configuration is via environment variables or hardcoded**

## Conclusions

1. **Only 1 custom env var:** `SB_DEV_TOKEN`
2. **Uses Windows system vars:** `ProgramData`, `ProgramFiles`
3. **No config file support** - env vars only
4. **Many settings hardcoded** - not configurable
5. **Default token is insecure** - should be changed
6. **Data stored in ProgramData** - standard Windows location
