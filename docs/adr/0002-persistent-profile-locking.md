# ADR 0002 — Persistent Profile Locking Strategy

## Context

Playwright `launch_persistent_context(user_data_dir)` requires exclusive access to the user data directory. Starting multiple contexts with the same directory causes corruption or undefined behavior.

Need to:
- Prevent concurrent access to same profile
- Handle crash recovery gracefully
- Provide informative error messages
- Enforce concurrency limits

## Decision

1. **Enforce unique `user_data_dir` per profile**

2. **Implement robust locking mechanism:**
   - Per-profile lock file: `<user_data_dir>/.lock`
   - Use Windows exclusive file handle via `portalocker`
   - Lock contains metadata: pid, timestamp, run-id

3. **Concurrency limits:**
   - Default: 10 concurrent profiles
   - Hard max: 15 concurrent profiles

4. **Stale lock recovery policy:**
   - Lock age > 1 hour AND process dead → Auto-recover
   - Lock age > 2 hours → Force recover
   - Process alive → Reject (truly locked)

## Status

**Accepted (Locked)**

## Consequences

### Positive
- Prevents data corruption from concurrent access
- Graceful handling of crashes
- Clear error messages when profile is locked
- Automatic recovery from stale locks

### Negative
- Additional complexity in lock management
- Must handle edge cases (process death, system reboot)

### Implementation Notes
- Engine must implement lock acquisition, release, and crash recovery
- CLI must display informative errors when lock present
- On engine startup, scan for and recover stale locks

## Risks

- Lock file corruption could require manual intervention
- Network file systems may have locking issues (not supported)

