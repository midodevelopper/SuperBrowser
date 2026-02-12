# Anti-Detection Technical Specification

Technical architecture and implementation details for the advanced anti-detection system.

---

## 1. Scope and Goals

Implement 38+ anti-detection features for the Super Browser engine covering:
- Browser identity spoofing (Client Hints, automation masking, TLS fingerprints)
- Graphics/hardware fingerprint control (WebGPU, canvas, display properties)
- Device API simulation (battery, network, sensors)
- Media/content fingerprint control (speech, codecs, DRM)
- Permission/privacy management
- Network security (port scan protection, DNS configuration)
- Automation tools (cookie warming, fingerprint database, synchronizer)

All configuration stored in `profiles.config_json.advanced`. All features default to OFF.

---

## 2. Architecture Overview

### Backend (Python/FastAPI)

```
src/
  api/routes/
    profiles.py          # Main profile CRUD (~4000 lines)
    anti_detect.py       # Anti-detection policies
    advanced_presets.py   # Preset endpoints for Client Hints, WebGPU, TLS, speech
  api/schemas/
    advanced_features.py  # Pydantic models for all 38+ features
  anti_detect/
    templates/            # JavaScript injection templates (IIFE pattern)
      navigator.js        # Reference pattern
      client_hints.js     # SEC-CH-UA override
      automation.js       # Webdriver/Selenium/Playwright hiding
      webgpu.js           # navigator.gpu spoofing
      port_scan_protection.js  # Localhost/private network blocking
      battery.js          # Battery API spoofing
      sensors.js          # Accelerometer/Gyroscope
      network_info.js     # navigator.connection
      preferences.js      # prefers-color-scheme, prefers-reduced-motion
      permissions.js      # navigator.permissions.query()
      speech.js           # speechSynthesis.getVoices()
      drm.js              # requestMediaKeySystemAccess()
      privacy_mode.js     # Incognito detection bypass
      display.js          # screen.colorDepth, screen.pixelDepth
    script_generator.py   # Combines templates into injection script
    validator.py          # Validates anti-detection configurations
    presets.py            # QA/BALANCED/AGGRESSIVE presets
  core/
    playwright_manager.py # Browser management (~48KB)
  db/
    migrations/
      0022_add_advanced_features.sql  # Advanced feature tables
    models.py             # Pydantic DB models
```

### Frontend (React/TypeScript)

```
gui/src/
  pages/
    ProfileDetailPage.tsx  # Main profile UI with "Advanced" tab
  components/
    advanced/
      AdvancedSettingsPanel.tsx  # Master panel for all advanced features
  lib/
    api.ts                 # React Query hooks
    browser-presets.ts     # Frontend constants
```

---

## 3. Configuration Schema

### Master Configuration (AdvancedFeaturesConfig)

All advanced features are grouped under a single Pydantic model:

| Group | Models | Key Fields |
|-------|--------|------------|
| Identity | ClientHintsConfig, AutomationMaskingConfig | sec_ch_ua, sec_ch_ua_platform, hide_webdriver, hide_selenium |
| Hardware | BatteryConfig, NetworkInfoConfig, SensorsConfig | level, charging, effective_type, downlink, accelerometer |
| Graphics | WebGPUConfig, DisplayConfig, HardwareNoiseConfig | vendor_id, features, limits, color_depth, canvas_noise |
| Permissions | PermissionsConfig, PrivacyModeConfig, PreferencesConfig | geolocation, notifications, hide_incognito, color_scheme |
| Media | SpeechSynthesisConfig, DRMConfig | voices, widevine_level, match_os |
| Security | PortScanProtectionConfig, DNSConfig | block_localhost_scans, doh_enabled, prevent_dns_leak |
| Automation | CookieRobotConfig | warm_sites, warm_duration_seconds |

### Database Tables (Migration 0022)

| Table | Purpose |
|-------|---------|
| tls_fingerprint_presets | JA3/JA4/HTTP2 fingerprint presets per browser/OS |
| client_hints_presets | SEC-CH-UA header presets per browser/OS |
| webgpu_presets | GPU vendor/device/features/limits presets |
| speech_voices_presets | Voice lists per OS/locale |
| media_codecs_presets | Video/audio codec support per browser/OS |
| real_fingerprints | Imported real device fingerprints (exclusive reservation) |
| cookie_robot_sites | Warming site list with categories and durations |
| cookie_robot_runs | Warming run history per profile |
| synchronizer_sessions | Multi-profile sync session configuration |

---

## 4. Validation Rules / Constraints

### Critical Consistency Rules

| Rule | Detection Risk |
|------|---------------|
| `device_memory <= 8` | CRITICAL - values >8 are impossible in real Chrome |
| `hardware_concurrency` must be power of 2 (1, 2, 4, 8, 16, 32, 64) | MEDIUM |
| OS must match platform (`win10`/`win11` -> `Win32`, `macos*` -> `MacIntel`) | HIGH |
| OS must match user-agent OS string | HIGH |
| WebGL vendor/renderer must match claimed OS | HIGH |
| Timezone must match proxy IP geolocation | HIGH |

### OS-Platform Validation Matrix

| Operating System | Valid Platform Values |
|------------------|----------------------|
| `win10`, `win11` | `"Win32"` |
| `macos12`, `macos13`, `macos14` | `"MacIntel"` |
| `linux` | `"Linux x86_64"`, `"Linux i686"`, `"Linux armv81"` |
| `android13`, `android14` | `"Linux armv81"` |
| `ios16`, `ios17` | `"iPhone"`, `"iPad"` |

### OS-WebGL Validation Matrix

| Operating System | Valid WebGL Vendors |
|------------------|---------------------|
| `win10`, `win11` | `"Google Inc. (NVIDIA)"`, `"Google Inc. (Intel)"`, `"Google Inc. (AMD)"` |
| `macos*` | `"Apple Inc."`, `"Google Inc. (Apple)"` |
| `linux` | `"Google Inc. (NVIDIA)"`, `"Google Inc. (Intel)"`, `"Google Inc. (AMD)"`, `"Mesa"` |
| `android*` | `"Qualcomm"`, `"ARM"`, `"Google Inc."` |
| `ios*` | `"Apple Inc."` |

### Value Range Constraints

| Setting | Valid Range | Default |
|---------|-------------|---------|
| viewport.width | 320-7680 | 1920 |
| viewport.height | 240-4320 | 1080 |
| viewport.devicePixelRatio | 0.5-4.0 | 1 |
| hardware_concurrency | 1, 2, 4, 8, 16, 32, 64 | 8 |
| device_memory | 0.25, 0.5, 1, 2, 4, 8 | 8 |
| fonts.font_count | 10-100 | 50 |
| clientrects.noise_level | 0.0-1.0 | 0.1 |
| webgl.noise_intensity | 0.0001-0.01 | 0.0001 |
| hardware_noise (all channels) | 0-0.01 | 0.0001 |

---

## 5. Injection / Script Generation Pipeline

### JavaScript Template Pattern

All templates follow the IIFE pattern established by `navigator.js`:

```javascript
(function() {
    'use strict';
    const config = window.__sb_config || {};
    if (!config.feature_enabled) return;

    // Override browser APIs using Object.defineProperty
    // ...

    window.__sb_feature_loaded = true;
})();
```

### Script Generation Flow

```
generate_anti_detect_script(seed, techniques, advanced_config, aggressiveness)
  |
  +-> Build window.__sb_config object from profile settings
  +-> Load RNG with seed for deterministic noise
  +-> Load base templates (navigator, webgl, canvas, audio, fonts, media, clientrects, webrtc)
  +-> If advanced_config provided:
  |     +-> For each enabled feature, add config values to __sb_config
  |     +-> Load corresponding advanced template
  +-> Concatenate all scripts
  +-> Return combined injection script
```

### Template Loading

Templates are loaded from `src/anti_detect/templates/` via `load_template(name)`. The script generator maps advanced config keys to template names:

| Config Key | Template | Config Flag |
|------------|----------|-------------|
| `client_hints` | `client_hints.js` | `client_hints_enabled` |
| `automation` | `automation.js` | `automation_masking_enabled` |
| `webgpu` | `webgpu.js` | `webgpu_enabled` |
| `port_scan_protection` | `port_scan_protection.js` | `port_scan_protection_enabled` |
| `battery` | `battery.js` | `battery_enabled` |
| `sensors` | `sensors.js` | `sensors_enabled` |
| `network_info` | `network_info.js` | `network_info_enabled` |
| `preferences` | `preferences.js` | `preferences_enabled` |
| `permissions` | `permissions.js` | `permissions_enabled` |
| `speech_synthesis` | `speech.js` | `speech_enabled` |
| `drm` | `drm.js` | `drm_enabled` |
| `privacy_mode` | `privacy_mode.js` | `privacy_mode_enabled` |
| `display` | `display.js` | `display_enabled` |

### Injection Points

1. `context.add_init_script()` - Injected before any page scripts (for new pages)
2. `page.evaluate()` - Injected into existing pages on profile start

---

## 6. Preset Definitions

### Default TLS Presets

| Preset | Browser | OS | JA3 Hash |
|--------|---------|-----|----------|
| Chrome 131 Windows | Chrome 131 | Windows | `771,4865-4867-...` |
| Chrome 131 macOS | Chrome 131 | macOS | Same cipher suite, different HTTP/2 |
| Firefox 122 Windows | Firefox 122 | Windows | Different extension order |

### Default Client Hints Presets

| Preset | Platform | Mobile | Architecture |
|--------|----------|--------|-------------|
| Chrome 131 Windows | Windows 15.0.0 | false | x86/64 |
| Chrome 131 macOS | macOS 14.2.1 | false | arm/64 |
| Chrome 131 Android | Android 14 | true | arm/64 |

### Default WebGPU Presets

| Preset | GPU | Architecture | Features |
|--------|-----|-------------|----------|
| NVIDIA RTX 3060 | 0x10de/0x2484 | Ampere | depth-clip-control, texture-compression-bc, timestamp-query |
| Intel UHD 630 | 0x8086/0x3e92 | Coffee Lake | depth-clip-control, depth32float-stencil8, texture-compression-bc |

### Platform-Specific Defaults

The `get_default_advanced_config(os_type, is_mobile)` function returns platform-appropriate defaults:

- **Mobile**: Enables sensors, sets battery to 85%/not-charging, enables mobile client hints
- **macOS**: Sets platform to macOS, enables FairPlay DRM, disables PlayReady
- **Windows**: Enables PlayReady DRM, disables FairPlay

---

## 7. Observability Touchpoints

### Audit Events

| Event Type | Trigger |
|------------|---------|
| `profile.started` | Profile launch with anti-detection injection |
| `profile.updated` | Profile config changed |
| `fingerprint.tested` | Fingerprint test run against testing platform |

### Script Status Flags

Each template sets a window flag on successful load:
- `window.__sb_anti_detect_loaded`
- `window.__sb_navigator_overridden`
- `window.__sb_webgl_poisoned`
- `window.__sb_canvas_poisoned`
- `window.__sb_audio_poisoned`
- `window.__sb_media_masked`
- `window.__sb_client_hints_loaded`
- `window.__sb_automation_masked`
- `window.__sb_webgpu_spoofed`
- `window.__sb_port_scan_protected`
- `window.__sb_battery_spoofed`
- `window.__sb_sensors_spoofed`

### Testing Infrastructure

Comprehensive test endpoint (`POST /api/v1/profiles/{id}/comprehensive-test`) tests 63 features across 11 platforms (567+ total tests). Results include per-platform breakdown and category summary.

---

## 8. Security Considerations

- All JavaScript injection uses IIFE to avoid polluting global scope
- Port scan protection blocks localhost and private network access by default
- DNS leak prevention enabled by default when custom DNS is configured
- Real fingerprint database supports exclusive reservation to prevent fingerprint reuse
- Cookie robot respects site-specific warm durations and includes human behavior simulation
- Proxy credentials are never logged in audit events
- `fingerprint_seed` enables deterministic but unique fingerprints per profile
