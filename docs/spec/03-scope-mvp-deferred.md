# 3. Scope: MVP vs Deferred

> **IMPORTANT:** No scope reduction without written approval. Any reduction must go through ADR and owner sign-off.

---

## 3.1 MVP (In-Scope)

### Profile Management
- [x] Profiles CRUD (Create, Read, Update, Delete)
- [x] Clone profiles
- [x] Bulk create (CSV import)
- [x] Groups and tags
- [x] Create/Edit Wizard parity

### Session Management
- [x] Playwright persistent sessions per-profile `user_data_dir`
- [x] Start/stop browser contexts
- [x] Storage-state export/import
- [x] Session restore

### Cookie & Data Tools
- [x] Cookie import/export
- [x] Cookie collector (streaming events)
- [x] Bookmarks management
- [x] Extension packs

### Anti-Detection (JS-Level)
- [x] Canvas poisoning (seeded; low/medium/high)
- [x] WebGL vendor/renderer overrides + shader-level poisoning
- [x] WebGPU adapter info override
- [x] AudioContext jitter/alteration
- [x] Navigator property overrides
- [x] ClientRects / DOMRect perturbation
- [x] Fonts enumeration masking
- [x] Media device masking
- [x] WebRTC modes: Disabled / Basic alter / SDP munging
- [x] Fingerprint consistency engine (seed + deterministic RNG)
- [x] Fingerprint validator & presets (QA / Balanced / Aggressive)

### Anti-Detection (System/Network-Level)
- [x] NativeShim: TLS/JA3 fingerprint manipulation
- [x] NativeShim: DNS per-profile routing
- [x] NativeShim: STUN/TURN interception
- [x] OSHelper: MAC address spoofing (temporary)
- [x] OSHelper: Device name spoofing (temporary)
- [x] OSHelper: Firewall rules (opt-in only)

### Fingerprint DB
- [x] Empty by default
- [x] Import/export tooling
- [x] Validator for imported entries

### Infrastructure
- [x] Packaging (PyInstaller onedir)
- [x] Inno Setup installer
- [x] Self-hosted Windows CI runner
- [x] E2E test scaffolding
- [x] Audit logging

---

## 3.2 Deferred (NOT Removed, Scheduled Later)

| Feature | Status | Notes |
|---------|--------|-------|
| Custom Chromium fork | Deferred | Evaluate after NativeShim stabilizes |
| Telemetry/cloud sync | Deferred | NOT part of MVP |

> **Owner Decision (2026-01-26):** When Cloud Sync is implemented:
> - **Source of Truth:** Server-authoritative (السيرفر هو المرجع الرسمي)
> - **MVP Artifacts:** Artifacts 1-6 will sync from day one
| Multi-host clustering | Deferred | Future roadmap |
| Code signing | Deferred | Recommended for production |
| Fingerprint DB UI editor | Deferred | JSON import/export in MVP |
| GUI (Tauri) | Deferred | CLI-first for MVP |

---

## Implementation Status

| Milestone | Status | Features |
|-----------|--------|----------|
| M0 - Foundation | ✅ Complete | Health, migrations, structured logging |
| M1 - Profile CRUD | ✅ Complete | CRUD, start/stop, status |
| M2 - Sessions | ✅ Complete | Export/import, cookies, bookmarks, extensions |
| M3 - Anti-Detect | ✅ Complete | JS injection, policies, presets, validator |
| M4 - Native | 🚧 Placeholder | NativeShim, OSHelper (clients ready) |

---

*See [Implementation Phases](10-implementation-phases.md) for detailed milestone breakdown.*
