# 9. Observability & Logging

## 9.1 Structured Logging

### Format
All logs use JSON Lines (JSONL) format:

```json
{"ts": 1706300000, "level": "info", "service": "engine", "event": "profile_started", "profile_id": "abc123", "run_id": "xyz789"}
```

### Required Fields

| Field | Type | Description |
|-------|------|-------------|
| `ts` | int | Unix epoch milliseconds |
| `level` | string | debug, info, warn, error |
| `service` | string | engine, nativeshim, oshelper |
| `event` | string | Event name (snake_case) |

### Optional Context Fields

| Field | Description |
|-------|-------------|
| `profile_id` | Associated profile UUID |
| `run_id` | Run instance UUID |
| `msg` | Human-readable message |
| `error` | Error details |
| `meta` | Additional metadata |

---

## 9.2 Log Levels

| Level | Usage |
|-------|-------|
| `debug` | Detailed diagnostic info |
| `info` | Normal operations |
| `warn` | Recoverable issues |
| `error` | Failures requiring attention |

---

## 9.3 Event Types

### Engine Events

| Event | Level | Description |
|-------|-------|-------------|
| `engine_started` | info | Engine service started |
| `engine_stopped` | info | Engine service stopped |
| `profile_created` | info | Profile created |
| `profile_started` | info | Browser session started |
| `profile_stopped` | info | Browser session stopped |
| `lock_acquired` | info | Profile lock acquired |
| `lock_released` | info | Profile lock released |
| `migration_applied` | info | DB migration completed |

### Anti-Detection Events

| Event | Level | Description |
|-------|-------|-------------|
| `anti_detection_injected` | info | Scripts injected |
| `anti_detection_policy_created` | info | Policy created |
| `anti_detection_test_run` | info | Test executed |

### Error Events

| Event | Level | Description |
|-------|-------|-------------|
| `browser_launch_failed` | error | Browser failed to start |
| `lock_acquisition_failed` | warn | Lock already held |
| `migration_failed` | error | Migration error |

---

## 9.4 Audit Events

Audit events are stored in `audit_events` table for compliance:

> **Implementation Note (2026-01-26):** The audit DB write path is not yet wired. Events currently log to file only. The `log_audit_event()` function exists but is not called. See `reports_next2/14_audit_logs_write_path_proof.md` for evidence.

```json
{
  "id": "uuid",
  "ts": 1706300000,
  "event_type": "PROFILE_STARTED",
  "actor": "api",
  "profile_id": "abc123",
  "details_json": {"run_id": "xyz789"}
}
```

### Actor Types

| Actor | Description |
|-------|-------------|
| `api` | REST API request |
| `cli` | CLI command |
| `system` | Automated action |
| `user` | Direct user action |

### Retention
- Audit events retained for **365 days**
- Automatic cleanup via scheduled job

---

## 9.5 Playwright Tracing

| Setting | Value |
|---------|-------|
| Default | OFF |
| Enable | `--trace` flag or on-failure |
| Retention | 7 days |
| Location | `%ProgramData%\SuperBrowser\traces\` |

---

## 9.6 Log Files

| Log | Path | Retention |
|-----|------|-----------|
| Engine | `%ProgramData%\SuperBrowser\logs\engine.log` | 30 days |
| NativeShim | `%ProgramData%\SuperBrowser\logs\nativeshim.log` | 30 days |
| OSHelper | `%ProgramData%\SuperBrowser\logs\oshelper.log` | 30 days |

### Rotation
- Daily rotation
- Compressed after 1 day
- Deleted after 30 days

---

## 9.7 Implementation

> **API Endpoint Note (2026-01-26):** The `/api/v1/logs` and `/api/v1/audit` endpoints exist but are currently stubs that return empty arrays. Log file reading and audit DB querying are not yet implemented.

**Logger Setup:** `src/logging/logger.py`

Uses `structlog` for structured logging:

```python
import structlog

logger = structlog.get_logger(__name__)

logger.info(
    "profile_started",
    profile_id=profile.id,
    run_id=run_id,
)
```

---

## 9.8 Diagnostics Bundle

For troubleshooting, collect:
- Last 1000 log lines
- Current profile states
- Service status
- System info

```bash
sb diagnostics collect --output bundle.zip
```
