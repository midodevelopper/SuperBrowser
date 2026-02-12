# Concurrency Enforcement Report

**Date:** 2026-01-26
**Auditor:** Claude (Opus 4.5) - Deep Current-State Audit

## 1. Documented Limits

From documentation and code:
- **Default max:** 10 concurrent profiles
- **Hard max:** 15 concurrent profiles

## 2. Code Evidence

### EngineController (src/engine/controller.py)

```python
# Lines 28-32
class EngineController:
    def __init__(self) -> None:
        self._running_profiles: dict[str, Any] = {}
        self._max_concurrent = 10
        self._hard_max = 15
```

**Variables exist**, but...

### Enforcement Code?

```python
# Lines 55-66
async def start_profile(
    self,
    profile_id: str,
    headless: bool = False,
    open_urls: list[str] | None = None,
) -> dict[str, Any]:
    # TODO: Implement in M1
    # 1. Check concurrency limits
    # 2. Acquire lock on user_data_dir
    # ...
    raise NotImplementedError("Profile start not implemented in M0")
```

**CRITICAL:** The `start_profile` method raises `NotImplementedError`!

### Helper Properties (Unused)

```python
# Lines 106-114
@property
def running_count(self) -> int:
    """Get the number of currently running profiles."""
    return len(self._running_profiles)

@property
def can_start_more(self) -> bool:
    """Check if more profiles can be started."""
    return self.running_count < self._max_concurrent
```

These properties exist but are **NEVER CALLED** in the codebase.

## 3. Actual Profile Start Path

### Route (profiles.py:282-351)
```python
@router.post("/profiles/{profile_id}/start", ...)
async def start_profile(profile_id: str, request: StartRequest = Body(...)):
    # ...
    manager = get_playwright_manager()
    run_id = await manager.launch_profile(...)
```

**Uses PlaywrightManager, NOT EngineController!**

### PlaywrightManager (playwright_manager.py:65-196)
```python
async def launch_profile(self, profile: Profile, ...):
    async with self._lock:
        # Check if already running
        if profile.id in self._contexts:
            raise ProfileLockedError(...)

        # ... launch browser
```

**Only checks if SAME profile is already running, NOT total count!**

## 4. Search for Enforcement

### Semaphore/BoundedSemaphore
```bash
grep -rn "Semaphore\|BoundedSemaphore" src/
```
**Result:** No matches

### MAX_CONCURRENCY constant
```bash
grep -rn "MAX_CONCURRENCY\|HARD_LIMIT" src/
```
**Result:** Only in controller.py comments

### Concurrency check in routes
```bash
grep -rn "running_count\|can_start_more" src/
```
**Result:** Only defined in controller.py, never used

## 5. What DOES Exist

### Per-Profile Lock (lock_manager.py)
- Prevents SAME profile from running twice
- Uses file-based locking
- Does NOT limit total concurrent profiles

### PlaywrightManager Context Tracking
- Tracks `_contexts: dict[str, BrowserContext]`
- Checks for duplicate profile starts
- Does NOT enforce global limit

## 6. Risk Assessment

### Current State
| Scenario | Protected? |
|----------|-----------|
| Same profile started twice | ✅ Yes (lock) |
| 11 different profiles started | ❌ No limit |
| 20 different profiles started | ❌ No limit |
| 100 different profiles started | ❌ No limit |

### Potential Issues
1. **Memory exhaustion** - Each browser uses 200-500MB
2. **CPU overload** - Playwright contexts are heavy
3. **Port exhaustion** - Each context uses multiple ports
4. **System instability** - No graceful degradation

## 7. Conclusion

**CONCURRENCY LIMIT IS NOT ENFORCED**

| Aspect | Status |
|--------|--------|
| Limit variables defined | ✅ Yes |
| EngineController exists | ✅ Yes |
| EngineController used | ❌ No (NotImplementedError) |
| Semaphore/counter exists | ❌ No |
| Global limit checked | ❌ No |
| Per-profile lock | ✅ Yes (different purpose) |

## 8. Recommendation

To implement concurrency enforcement:

```python
# Option 1: Add to PlaywrightManager
class PlaywrightManager:
    _max_concurrent = 10
    _hard_max = 15

    async def launch_profile(self, ...):
        async with self._lock:
            if len(self._contexts) >= self._hard_max:
                raise ConcurrencyLimitError("Hard limit reached")
            if len(self._contexts) >= self._max_concurrent:
                # Queue or warn
                logger.warning("Default limit reached")
```

Or complete the EngineController implementation and route through it.
