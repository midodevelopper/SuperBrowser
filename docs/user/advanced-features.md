# Advanced Anti-Detection Features

User guide for Super Browser's advanced anti-detection capabilities.

---

## 1. Overview

Super Browser provides 38+ anti-detection features across multiple categories: browser identity, graphics/hardware, device APIs, media/content, permissions/privacy, security/network, and automation tools. Each feature can be enabled independently or via presets.

All advanced settings are stored in `profiles.config_json.advanced` and default to OFF for backward compatibility.

---

## 2. Feature Matrix

### Group A: Browser Identity & Detection (Critical Priority)

| Feature | Description |
|---------|-------------|
| Client Hints (SEC-CH-UA) | Override `navigator.userAgentData` with custom brand, platform, architecture |
| Automation Masking | Hide webdriver, Selenium, Puppeteer, Playwright markers |
| TLS/JA3/JA4 Fingerprinting | Apply TLS fingerprint presets matching real browsers |
| HTTP/2 Fingerprinting | Control HTTP/2 SETTINGS frame order |

### Group B: Graphics & Hardware (High Priority)

| Feature | Description |
|---------|-------------|
| WebGPU Fingerprinting | Override `navigator.gpu`, GPUAdapter info, features, limits |
| Intelligent Canvas | Context-aware canvas spoofing |
| Hardware Noise Unification | Unified noise settings across canvas, WebGL, audio, WebGPU, clientrects |
| Display/Screen Properties | Override color depth, pixel depth, HDR capabilities |

### Group C: Device APIs (Medium Priority)

| Feature | Description |
|---------|-------------|
| Battery Status API | Spoof battery level, charging state |
| Network Information API | Spoof connection type, downlink, RTT |
| Device Sensors | Accelerometer, Gyroscope, Magnetometer spoofing |
| Device Orientation | DeviceOrientationEvent spoofing |

### Group D: Media & Content (Medium Priority)

| Feature | Description |
|---------|-------------|
| Speech Synthesis | Override `speechSynthesis.getVoices()` |
| Media Codecs | Spoof `canPlayType()` results |
| DRM/EME Capabilities | Widevine, PlayReady, FairPlay support control |
| Keyboard Layout | `navigator.keyboard` API spoofing |

### Group E: Permissions & Privacy (Medium Priority)

| Feature | Description |
|---------|-------------|
| Permissions API | Override permission states (geolocation, camera, etc.) |
| Privacy Mode Detection | Hide incognito/private browsing mode |
| Storage Quota | Spoof `navigator.storage.estimate()` |
| CSS Fingerprinting | Block CSS-based fingerprinting |

### Group F: Security & Network (High Priority)

| Feature | Description |
|---------|-------------|
| Port Scan Protection | Block localhost and private network scans |
| DNS Configuration | DoH, custom DNS servers, DNS leak prevention |

### Group G: Automation & Tools (Lower Priority)

| Feature | Description |
|---------|-------------|
| Cookie Robot | Automated profile warming (visit sites to build cookie history) |
| Real Fingerprint Database | Import and use real device fingerprints |
| Profile Templates | Pre-configured profile templates |
| Synchronizer | Multi-profile sync via WebSocket |

---

## 3. Profile Settings Summary

### Frontend UI Structure

The profile detail page has these tabs:

| Tab | Description |
|-----|-------------|
| General | Name, group, tags |
| Fingerprint | Core fingerprint settings (navigator, viewport, WebGL, canvas, audio) |
| Proxy | Proxy server configuration |
| Cookies | View/import/export cookies |
| Bookmarks | Manage browser bookmarks |
| Extensions | Attach/detach extension packs |
| Sessions | Export/restore full sessions |
| Network | TLS profiles, DNS resolvers |
| Settings Test | Run fingerprint verification tests (11 platforms) |
| Advanced | Advanced anti-detection features (new) |

### Key Settings

- **Operating System**: Selectable (`win10`, `win11`, `macos14`, `linux`, `android14`, `ios17`, etc.) - must be consistent with platform and user agent.
- **Viewport**: Screen width/height (320-7680 x 240-4320) and device pixel ratio (0.5-4.0).
- **Navigator**: Hardware concurrency (1-128), device memory (0.25-8 GB, never exceed 8), languages, DNT.
- **WebGL**: Vendor/renderer pairs must be consistent with claimed OS.
- **Canvas/Audio**: Use `"noise"` mode (never `"block"` or `"off"` for canvas).
- **WebRTC**: Use `"basic_alter"` mode for proxy IP exposure with local IP hidden.
- **Fingerprint Seed**: Deterministic seed for reproducible fingerprints across sessions.

### IP-Based Auto-Fill

Three auto-fill toggles use IP geolocation at profile launch:
- `fill_timezone_based_on_ip` - Auto-fills timezone_id and locale
- `fill_language_based_on_ip` - Auto-fills navigator.languages
- `fill_based_on_ip` - Auto-fills geolocation coordinates

---

## 4. Anti-Detection Toggles

### Preset Aggressiveness Levels

| Setting | QA (Testing) | Balanced (Default) | Aggressive (Maximum) |
|---------|--------------|-------------------|---------------------|
| Canvas Noise | Low | Medium | High |
| WebGL Override | Report only | Vendor/renderer | Full + fake params |
| Audio Noise | Low | Medium | High |
| Navigator Override | Minimal | Platform/plugins | Full + fake values |
| ClientRects | Disabled | Low noise | Medium noise |
| Font Masking | Disabled | 11 fonts masked | 25 fonts masked |
| Media Devices | Real | 2 cameras, 1 mic | 0 cameras, 0 mics |
| WebRTC Mode | Real (leaks IP) | basic_alter | sdp_munge (full hide) |
| Battery API | Real | Spoofed | Fake values |
| Permissions | Real | Altered | Hidden |

### Browser Anti-Automation Chrome Arguments

Applied automatically to all profiles:
- `--disable-blink-features=AutomationControlled`
- `--disable-features=AutomationControlled`
- `--disable-infobars`
- `--enable-automation=false`

---

## 5. Presets and Templates

### Windows Chrome Standard (Most Common)

| Setting | Value |
|---------|-------|
| Operating System | `win10` |
| User Agent | Chrome 131 on Windows NT 10.0 |
| Platform | `Win32` |
| Resolution | 1920x1080, DPR 1 |
| Hardware Concurrency | 8 |
| Device Memory | 8 |
| WebGL Vendor | `Google Inc. (NVIDIA)` |
| WebGL Renderer | NVIDIA GeForce GTX 1650 |

### macOS Safari User

| Setting | Value |
|---------|-------|
| Operating System | `macos14` |
| Platform | `MacIntel` |
| Resolution | 1440x900, DPR 2 |
| WebGL Vendor | `Apple Inc.` |
| WebGL Renderer | `Apple M1` |

---

## 6. Known Limitations

- `device_memory` values above 8 are impossible in real Chrome and will trigger bot detection.
- Canvas `"block"` mode breaks many websites and is detectable.
- Disabling WebGL is unusual and detectable.
- WebRTC `"disabled"` mode may break video calls.
- Setting speakers to 0 is unusual and may be a fingerprint indicator.
- `clientrects.noise_level` above 1.0 may cause layout issues.
- Whoer and FingerprintJS Demo testing platforms may timeout due to network latency.

---

## 7. Troubleshooting

| Issue | Likely Cause | Solution |
|-------|--------------|----------|
| Script not loaded | Existing pages before injection | Refresh page or restart profile |
| Navigator values wrong | Config not saved properly | Check config_json in database |
| WebGL not spoofed | `webgl.enabled = false` | Enable WebGL in settings |
| Canvas hash unchanged | `canvas.mode = "off"` | Set to `"noise"` |
| WebRTC IP leaked | `webrtc.mode = "real"` | Change to `"basic_alter"` |
| Bot detection failed | Multiple inconsistencies | Check OS/UA/Platform consistency |
| Profile won't start | Corrupted user data dir | Clear or delete user_data_dir |

---

## 8. Related Documentation

- [Quick Start Guide](quickstart.md) - Getting started with basic profiles
- [CLI Reference](cli-reference.md) - Command-line API interaction
- [Installation Guide](installation.md) - System requirements and setup
- [Anti-Detection Spec](../spec/anti-detect.md) - Technical architecture and implementation details
- [Observability System](../OBSERVABILITY_SYSTEM.md) - Logging and monitoring
