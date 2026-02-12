# 16. Concurrency Path Proof

## Summary

Concurrency is managed through a **max_concurrent limit** and **file-based locking**, with `asyncio.Lock` for internal state.

## Evidence

### Max Concurrent Limit

**Source:** `src/engine/controller.py:31`
```python
self._max_concurrent = 10
```

**Source:** `src/db/migrations/0001_create_settings.sql:15`
```sql
INSERT OR IGNORE INTO settings (key, value) VALUES ('max_concurrent_profiles', '10');
```

### Concurrency Check

**Source:** `src/engine/controller.py:53, 114`
```python
# Line 53 - raises exception if limit reached
ConcurrencyLimitException: If max concurrent profiles reached

# Line 114 - availability check
return self.running_count < self._max_concurrent
```

### File-Based Profile Locking

**Source:** `src/core/lock_manager.py`

The `LockManager` class provides:

| Method | Purpose |
|--------|---------|
| `acquire_lock(user_data_dir, run_id, ...)` | Create lock file |
| `release_lock(user_data_dir, run_id)` | Remove lock file |
| `is_locked(user_data_dir)` | Check if locked |
| `read_lock(user_data_dir)` | Read lock info |
| `is_stale(lock_info)` | Check if lock expired |
| `recover_stale_lock(user_data_dir)` | Clean up stale locks |
| `get_lock_info(user_data_dir)` | Get detailed lock state |

**Lock file path:** `{user_data_dir}/session.lock`

**Lock file content:**
```json
{
  "run_id": "<uuid>",
  "pid": <process_id>,
  "acquired_at": <timestamp>,
  "...": "..."
}
```

### Playwright Manager Lock

**Source:** `src/core/playwright_manager.py:56, 88, 211`
```python
# Line 56 - internal asyncio lock
self._lock = asyncio.Lock()

# Line 88 - used during launch
async with self._lock:
    # ... launch browser

# Line 211 - used during operations
async with self._lock:
    # ... internal state management
```

### Lock Acquisition During Launch

**Source:** `src/core/playwright_manager.py:110`
```python
LockManager.acquire_lock(
    user_data_dir=profile.user_data_dir,
    run_id=run_id,
    ...
)
```

### Lock Release During Stop

**Source:** `src/core/playwright_manager.py:188`
```python
LockManager.release_lock(profile.user_data_dir, run_id)
```

**Source:** `src/api/routes/profiles.py:383`
```python
LockManager.release_lock(profile.user_data_dir)
```

### CLI Lock Management

**Source:** `src/cli/sb.py:434, 452, 477, 492`
- Check lock info before operations
- Manual lock release command
- Stale lock recovery

## Start Paths Analysis

### 1. API Profile Start

```
POST /profiles/{id}/start
  -> profiles.py router
  -> PlaywrightManager.launch()
  -> LockManager.acquire_lock()
  -> Browser launches with Playwright
```

### 2. CLI Profile Start

```
sb profile start <id>
  -> sb.py CLI handler
  -> HTTP request to API
  -> Same flow as API
```

### 3. Headless Start

```
POST /profiles/{id}/start?headless=true
  -> Same flow, browser runs headless
```

## Concurrency Protections

| Protection | Implementation | Location |
|------------|----------------|----------|
| Max concurrent limit | `_max_concurrent = 10` | controller.py |
| Per-profile lock | File-based `session.lock` | lock_manager.py |
| Internal state lock | `asyncio.Lock()` | playwright_manager.py |
| Stale lock detection | Timestamp + PID check | lock_manager.py |
| Lock recovery | Manual/automatic cleanup | lock_manager.py |

## Exception Types

| Exception | Raised When |
|-----------|-------------|
| `ConcurrencyLimitException` | Max concurrent profiles reached |
| `ProfileLockedError` | Profile already has active session |

## Conclusion

**Concurrency is IMPLEMENTED but not heavily enforced**

Working features:
- Max 10 concurrent profiles (configurable in settings)
- File-based locking prevents same profile from running twice
- asyncio.Lock protects internal state
- Stale lock recovery available

Limitations:
- No distributed locking (single machine only)
- No rate limiting on API endpoints
- Lock is per-profile, not per-user
- Max concurrent is a soft limit (could be bypassed with direct DB access)

The concurrency model is appropriate for single-machine usage with the Python server managing all browser instances.
