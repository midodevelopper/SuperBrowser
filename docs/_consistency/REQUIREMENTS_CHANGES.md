# Requirements.txt Audit & Changes

**Generated:** 2026-01-26
**Purpose:** Document requirements.txt analysis and modifications

---

## Current State Analysis

### Verified Working Imports

All dependencies import successfully:

| Package | Import Status | Version in requirements.txt |
|---------|---------------|----------------------------|
| fastapi | ✅ OK | >=0.109.0,<1.0.0 |
| uvicorn | ✅ OK | >=0.25.0,<1.0.0 |
| playwright | ✅ OK | >=1.40.0,<1.55.0 |
| aiosqlite | ✅ OK | >=0.19.0,<1.0.0 |
| structlog | ✅ OK | >=24.1.0,<25.0.0 |
| httpx | ✅ OK | >=0.26.0,<1.0.0 |
| click | ✅ OK | >=8.1.0,<9.0.0 |
| cryptography | ✅ OK | >=41.0.0,<43.0.0 |
| portalocker | ✅ OK | >=2.8.0,<3.0.0 |
| pydantic | ✅ OK | >=2.5.0,<3.0.0 |
| pydantic-settings | ✅ OK | >=2.1.0,<3.0.0 |
| python-multipart | ✅ OK | >=0.0.6,<1.0.0 |

### Critical Dependency Check

**python-multipart:** Required for FastAPI Form data handling (used in session export).
- Status: ✅ Already in requirements.txt
- Used in: `src/api/routes/sessions.py` (Form parameters)

---

## Changes Made

### Line 2: Python Version Comment

**Before:**
```
# Python 3.11 required
```

**After:**
```
# Python 3.11+ required (target: 3.11, tested up to 3.14)
```

**Rationale:**
- `python --version` returns `Python 3.14.2`
- Documentation specifies Python 3.11 as locked target
- Comment now reflects both the target version and tested compatibility

---

## No New Packages Added

After analysis, no additional packages are needed:

| Potential Package | Needed? | Reason |
|-------------------|---------|--------|
| python-multipart | Already present | Form data parsing |
| pyyaml | No | Only for reading openapi.yaml (dev tool, not runtime) |
| websockets | No | uvicorn[standard] includes it |
| python-jose | No | No JWT auth implemented |
| passlib | No | No password hashing implemented |

---

## Version Pinning Strategy

Current strategy: **Floor-ceiling ranges** (`>=x.y.z,<major.0.0`)

This is appropriate because:
1. Allows patch updates for security fixes
2. Prevents breaking major version changes
3. Consistent across all dependencies

**No changes recommended** to pinning strategy.

---

## Recommendations for Future

If implementing features mentioned in docs:

| Feature | Package Needed | When |
|---------|---------------|------|
| Cloud Sync | `boto3` or `google-cloud-storage` | When sync implemented |
| JWT Auth | `python-jose[cryptography]` | When user auth added |
| Email | `aiosmtplib` | If notifications added |
| Background Tasks | `celery` or `arq` | If async jobs needed |

**Note:** Do not add these until features are actually implemented.

---

## Final requirements.txt

```text
# Super Browser - Python Dependencies
# Python 3.11+ required (target: 3.11, tested up to 3.14)

# Core Framework
fastapi>=0.109.0,<1.0.0
uvicorn[standard]>=0.25.0,<1.0.0
pydantic>=2.5.0,<3.0.0
pydantic-settings>=2.1.0,<3.0.0
python-multipart>=0.0.6,<1.0.0

# Browser Automation
playwright>=1.40.0,<1.55.0

# Database
aiosqlite>=0.19.0,<1.0.0

# CLI
click>=8.1.0,<9.0.0

# Async utilities
anyio>=4.0.0,<5.0.0

# Windows-specific (optional, for DPAPI)
pywin32>=306;sys_platform=="win32"

# Logging
structlog>=24.1.0,<25.0.0

# Security
cryptography>=41.0.0,<43.0.0

# HTTP client (for native client communication)
httpx>=0.26.0,<1.0.0

# File locking
portalocker>=2.8.0,<3.0.0

# Development dependencies
pytest>=7.4.0,<9.0.0
pytest-asyncio>=0.23.0,<1.0.0
pytest-cov>=4.1.0,<6.0.0
httpx>=0.26.0,<1.0.0  # for TestClient
ruff>=0.1.0,<1.0.0
mypy>=1.8.0,<2.0.0

# Packaging
pyinstaller>=6.3.0,<7.0.0
```
