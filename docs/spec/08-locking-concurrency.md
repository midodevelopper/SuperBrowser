# 8. Locking & Concurrency

## 8.1 Goals

- Prevent concurrent access to same `user_data_dir`
- Enforce concurrency limits (10 default, 15 hard max)
- Handle crash recovery gracefully
- Provide informative error messages

---

## 8.2 Lock Mechanism

### Lock File
- Path: `<user_data_dir>/.lock`
- Format: JSON with metadata

```json
{
  "pid": 12345,
  "locked_at": 1706300000,
  "run_id": "uuid-here"
}
```

### Lock Library
- Uses `portalocker` for cross-platform file locking
- Exclusive lock with non-blocking acquisition

---

## 8.3 Lock Algorithm

### Acquire Lock

```python
1. Check if lock file exists
2. If exists, read lock info
3. Check if lock is stale:
   a. Age > STALE_LOCK_THRESHOLD (1 hour)
   b. Process with PID not alive
4. If stale, remove lock file
5. If not stale, raise ProfileLockedError
6. Create lock file with exclusive lock
7. Write metadata (pid, timestamp, run_id)
```

### Release Lock

```python
1. Verify run_id ownership (optional)
2. Delete lock file
3. Log release event
```

---

## 8.4 Stale Lock Recovery

| Condition | Action |
|-----------|--------|
| Lock age > 1 hour AND process dead | Auto-recover |
| Lock age > 2 hours | Force recover |
| Process alive | Reject (truly locked) |

---

## 8.5 Concurrency Limits

| Setting | Value | Enforcement |
|---------|-------|-------------|
| Default max | 10 | Queue additional starts |
| Hard max | 15 | Reject if exceeded |

### Enforcement (TODO)
```python
async def enforce_concurrency():
    running_count = await get_running_profile_count()
    if running_count >= HARD_MAX:
        raise ConcurrencyLimitError("Hard limit reached")
    if running_count >= DEFAULT_MAX:
        # Queue or warn
        logger.warning("Default limit reached, queuing")
```

> **Note:** Concurrency enforcement is documented but not yet implemented in code.

---

## 8.6 Error Handling

### ProfileLockedError

```json
{
  "code": "PROFILE_LOCKED",
  "message": "Profile abc123 is already locked by PID 12345",
  "details": {
    "profile_id": "abc123",
    "locked_by_pid": 12345,
    "locked_at": 1706300000,
    "run_id": "uuid"
  }
}
```

---

## 8.7 Crash Recovery

On engine startup:
1. Scan all profile directories for `.lock` files
2. For each lock, check if stale
3. Recover stale locks
4. Update run_instances to FAILED if orphaned

---

## 8.8 Implementation

**Lock Manager:** `src/core/lock_manager.py`

Key classes:
- `LockManager` - Static methods for lock operations
- `ProfileLockedError` - Exception with lock info
- `LockError` - Base exception

Key methods:
- `acquire_lock(user_data_dir, run_id)`
- `release_lock(user_data_dir, run_id)`
- `is_locked(user_data_dir)`
- `is_stale(lock_info)`
- `recover_stale_lock(user_data_dir)`
