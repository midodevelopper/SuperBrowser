# 1. Executive Summary

## Project Overview

| Field | Value |
|-------|-------|
| **Project Name** | Super Browser |
| **Purpose** | Local multi-profile browser manager (CLI-first) for QA/testing, account separation, and privacy |
| **Architecture** | Python FastAPI engine controlling Playwright persistent contexts with native helpers |
| **Target Platform** | GCP Windows Server VM (Administrator) |
| **Deliverable** | Windows EXE with installer |

## Key Features

### Profile Management
- Profile CRUD with Create/Edit Wizard
- Clone, bulk create (CSV import)
- Groups and tags organization

### Session Management
- Start/stop persistent sessions (Playwright persistent contexts)
- Storage-state export/import
- Session restore capability

### Cookie & Data Tools
- Cookie import/export
- Cookie collector (streaming events)
- Bookmark sets
- Extension packs

### Anti-Detection (JS-Level)
- Canvas poisoning (seeded; low/medium/high)
- WebGL vendor/renderer overrides + shader-level poisoning
- AudioContext jitter/alteration
- Navigator property overrides
- ClientRects/DOMRect perturbation
- Fonts enumeration masking
- Media device masking
- WebRTC modes: Disabled / Basic alter / SDP munging
- Fingerprint consistency engine (seed + deterministic RNG)

### Anti-Detection (System/Network-Level)
- NativeShim: TLS/JA3 fingerprint manipulation
- NativeShim: DNS per-profile routing
- NativeShim: STUN/TURN interception
- OSHelper: MAC address spoofing (temporary)
- OSHelper: Device name spoofing (temporary)
- OSHelper: Firewall rules (opt-in only)

### Infrastructure
- Packaging (PyInstaller onedir)
- Inno Setup installer
- Self-hosted Windows CI runner
- Audit logging

## Runtime Stack

| Component | Technology |
|-----------|------------|
| Language | Python 3.11 |
| API Framework | FastAPI |
| Browser Automation | Playwright (Python) >=1.40,<1.55 |
| Database | SQLite |
| Native Helpers | NativeShim (Rust) + OSHelper (Go/PowerShell) |
| Packaging | PyInstaller + Inno Setup |

## Quick Start

```bash
# Start server
python -m uvicorn src.api.main:app --host 127.0.0.1 --port 8000

# View API docs
open http://127.0.0.1:8000/api/v1/docs

# CLI usage
sb profile list
sb profile create --name "My Profile"
sb profile start <profile-id>
```

---

*See [Locked Decisions](02-locked-decisions.md) for immutable architectural choices.*
