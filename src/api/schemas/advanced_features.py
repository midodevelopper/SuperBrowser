"""
Advanced Anti-Detection Feature Schemas

Pydantic models for 38+ advanced anti-detection features including:
- Client Hints (SEC-CH-UA)
- Automation Masking
- WebGPU Fingerprinting
- Port Scan Protection
- Battery/Network/Sensor APIs
- Permissions and Privacy Mode
- Speech Synthesis and DRM
- Cookie Robot and Profile Warming
"""

from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator


# ============================================================================
# CLIENT HINTS (SEC-CH-UA)
# ============================================================================


class ClientHintsBrand(BaseModel):
    """A single brand entry for User-Agent Client Hints."""

    brand: str = Field(default="Google Chrome", description="Browser brand name")
    version: str = Field(default="131", description="Browser version")


class ClientHintsConfig(BaseModel):
    """
    User-Agent Client Hints Configuration.

    Controls the navigator.userAgentData API and SEC-CH-UA headers.
    Essential for modern browser fingerprint consistency.
    """

    enabled: bool = Field(default=True, description="Enable Client Hints spoofing")
    preset_id: str | None = Field(default=None, description="Use a preset configuration")

    # Low-entropy hints (always sent)
    brands: list[ClientHintsBrand] = Field(
        default_factory=lambda: [
            ClientHintsBrand(brand="Google Chrome", version="131"),
            ClientHintsBrand(brand="Chromium", version="131"),
            ClientHintsBrand(brand="Not_A Brand", version="24"),
        ],
        description="Browser brand list",
    )
    mobile: bool = Field(default=False, description="Is mobile device")
    platform: str = Field(default="Windows", description="Platform name")

    # High-entropy hints (sent on request)
    platform_version: str = Field(default="15.0.0", description="Platform version")
    architecture: str = Field(default="x86", description="CPU architecture")
    bitness: str = Field(default="64", description="CPU bitness")
    model: str = Field(default="", description="Device model (mobile only)")
    full_version_list: list[ClientHintsBrand] | None = Field(
        default=None, description="Full version list (defaults to brands)"
    )
    wow64: bool = Field(default=False, description="WoW64 mode (32-bit on 64-bit Windows)")

    @field_validator("platform")
    @classmethod
    def validate_platform(cls, v: str) -> str:
        valid_platforms = ["Windows", "macOS", "Linux", "Android", "Chrome OS", "iOS"]
        if v not in valid_platforms:
            # Allow custom but warn
            pass
        return v

    @field_validator("architecture")
    @classmethod
    def validate_architecture(cls, v: str) -> str:
        valid_archs = ["x86", "arm", ""]
        if v not in valid_archs:
            pass
        return v


# ============================================================================
# AUTOMATION MASKING
# ============================================================================


class AutomationMaskingConfig(BaseModel):
    """
    Hide automation markers from detection scripts.

    Removes traces of Playwright, Puppeteer, Selenium, and other
    automation frameworks that websites use to detect bots.
    """

    enabled: bool = Field(default=True, description="Enable automation masking")

    # Webdriver detection
    hide_webdriver: bool = Field(default=True, description="Hide navigator.webdriver")

    # Chrome-specific markers
    hide_chrome_cdc: bool = Field(default=True, description="Hide cdc_* variables")
    hide_chrome_driver: bool = Field(default=True, description="Hide ChromeDriver markers")

    # Framework-specific markers
    hide_selenium: bool = Field(default=True, description="Hide Selenium markers")
    hide_puppeteer: bool = Field(default=True, description="Hide Puppeteer markers")
    hide_playwright: bool = Field(default=True, description="Hide Playwright markers")

    # Browser object fixes
    fake_plugins: bool = Field(default=True, description="Add fake plugins array")
    fake_plugins_count: int = Field(default=5, ge=0, le=20, description="Number of fake plugins")
    fake_mime_types: bool = Field(default=True, description="Add fake MIME types")
    fake_chrome_runtime: bool = Field(default=True, description="Fake chrome.runtime object")
    fake_chrome_app: bool = Field(default=True, description="Fake chrome.app object")

    # Permission consistency
    notification_permission: Literal["prompt", "granted", "denied"] = Field(
        default="prompt", description="Default notification permission state"
    )


# ============================================================================
# WEBGPU FINGERPRINTING
# ============================================================================


class WebGPULimits(BaseModel):
    """WebGPU adapter limits configuration."""

    maxTextureDimension1D: int = Field(default=16384, description="Max 1D texture dimension")
    maxTextureDimension2D: int = Field(default=16384, description="Max 2D texture dimension")
    maxTextureDimension3D: int = Field(default=2048, description="Max 3D texture dimension")
    maxTextureArrayLayers: int = Field(default=2048, description="Max texture array layers")
    maxBindGroups: int = Field(default=4, description="Max bind groups")
    maxBindingsPerBindGroup: int = Field(default=1000, description="Max bindings per bind group")
    maxDynamicUniformBuffersPerPipelineLayout: int = Field(default=10)
    maxDynamicStorageBuffersPerPipelineLayout: int = Field(default=8)
    maxSampledTexturesPerShaderStage: int = Field(default=16)
    maxSamplersPerShaderStage: int = Field(default=16)
    maxStorageBuffersPerShaderStage: int = Field(default=10)
    maxStorageTexturesPerShaderStage: int = Field(default=8)
    maxUniformBuffersPerShaderStage: int = Field(default=12)
    maxUniformBufferBindingSize: int = Field(default=65536)
    maxStorageBufferBindingSize: int = Field(default=4294967292)
    maxVertexBuffers: int = Field(default=8)
    maxBufferSize: int = Field(default=4294967296)
    maxVertexAttributes: int = Field(default=16)
    maxVertexBufferArrayStride: int = Field(default=2048)
    maxInterStageShaderComponents: int = Field(default=120)
    maxColorAttachments: int = Field(default=8)
    maxColorAttachmentBytesPerSample: int = Field(default=32)
    maxComputeWorkgroupStorageSize: int = Field(default=32768)
    maxComputeInvocationsPerWorkgroup: int = Field(default=1024)
    maxComputeWorkgroupSizeX: int = Field(default=1024)
    maxComputeWorkgroupSizeY: int = Field(default=1024)
    maxComputeWorkgroupSizeZ: int = Field(default=64)
    maxComputeWorkgroupsPerDimension: int = Field(default=65535)


class WebGPUConfig(BaseModel):
    """
    WebGPU Fingerprint Configuration.

    Controls the navigator.gpu API and GPUAdapter properties.
    WebGPU is increasingly used for fingerprinting due to its
    detailed hardware information exposure.
    """

    enabled: bool = Field(default=False, description="Enable WebGPU spoofing")
    preset_id: str | None = Field(default=None, description="Use a preset GPU configuration")

    # GPU Adapter Info
    vendor_id: str = Field(default="0x10de", description="PCI vendor ID (hex)")
    device_id: str = Field(default="0x2484", description="PCI device ID (hex)")
    vendor: str = Field(default="NVIDIA Corporation", description="GPU vendor name")
    architecture: str = Field(default="Ampere", description="GPU architecture")
    description: str = Field(default="NVIDIA GeForce RTX 3060", description="GPU description")

    # Features and limits
    features: list[str] = Field(
        default_factory=lambda: [
            "depth-clip-control",
            "depth32float-stencil8",
            "texture-compression-bc",
            "timestamp-query",
            "indirect-first-instance",
        ],
        description="Supported WebGPU features",
    )
    limits: WebGPULimits = Field(default_factory=WebGPULimits, description="GPU limits")

    # Noise
    noise_enabled: bool = Field(default=True, description="Add noise to GPU computations")
    noise_level: float = Field(default=0.0001, ge=0, le=0.01, description="Noise intensity")


# ============================================================================
# PORT SCAN PROTECTION
# ============================================================================


class PortScanProtectionConfig(BaseModel):
    """
    Protect against port scanning attacks.

    Websites can probe localhost and private network ports to
    identify running services and create a unique fingerprint.
    This blocks such scanning attempts.
    """

    enabled: bool = Field(default=True, description="Enable port scan protection")

    # Network blocking
    block_localhost: bool = Field(default=True, description="Block localhost/127.0.0.1 requests")
    block_private_networks: bool = Field(
        default=True, description="Block private network ranges (10.x, 172.16-31.x, 192.168.x)"
    )
    block_link_local: bool = Field(default=True, description="Block link-local addresses (169.254.x)")

    # Port configuration
    blocked_ports: list[int] = Field(
        default_factory=lambda: [
            22,     # SSH
            3389,   # RDP
            5900,   # VNC
            5938,   # TeamViewer
            6881,   # BitTorrent
            8080,   # HTTP Proxy
            9222,   # Chrome DevTools
            9229,   # Node.js Debug
        ],
        description="Specific ports to always block",
    )
    allowed_ports: list[int] = Field(
        default_factory=list, description="Ports to allow (overrides blocking)"
    )

    # Domain whitelist
    whitelist_domains: list[str] = Field(
        default_factory=list, description="Domains allowed to access blocked resources"
    )

    # Response behavior
    fail_silently: bool = Field(
        default=True, description="Fail silently (vs. throwing visible errors)"
    )


# ============================================================================
# BATTERY API
# ============================================================================


class BatteryConfig(BaseModel):
    """
    Battery Status API Configuration.

    The Battery API can reveal unique device characteristics.
    This allows spoofing battery state to prevent fingerprinting.
    """

    enabled: bool = Field(default=True, description="Enable Battery API spoofing")

    # Battery state
    level: float = Field(default=1.0, ge=0.0, le=1.0, description="Battery level (0.0-1.0)")
    charging: bool = Field(default=True, description="Is charging")
    charging_time: int = Field(default=0, ge=0, description="Seconds until full (0 if full)")
    discharging_time: int = Field(
        default=0, ge=0, description="Seconds until empty (0 for Infinity)"
    )

    # Behavior
    randomize_on_session: bool = Field(
        default=False, description="Randomize values each session"
    )

    @field_validator("level")
    @classmethod
    def validate_level(cls, v: float) -> float:
        # Round to 2 decimal places like real browsers
        return round(v, 2)


# ============================================================================
# NETWORK INFORMATION API
# ============================================================================


class NetworkInfoConfig(BaseModel):
    """
    Network Information API Configuration.

    Controls navigator.connection properties which can reveal
    connection type and quality characteristics.
    """

    enabled: bool = Field(default=True, description="Enable Network Info API spoofing")

    # Connection type
    effective_type: Literal["slow-2g", "2g", "3g", "4g"] = Field(
        default="4g", description="Effective connection type"
    )
    type: Literal["bluetooth", "cellular", "ethernet", "wifi", "wimax", "other", "none", "unknown"] = Field(
        default="wifi", description="Connection type"
    )

    # Connection quality
    downlink: float = Field(default=10.0, ge=0, description="Downlink speed in Mbps")
    downlink_max: float = Field(default=100.0, ge=0, description="Max downlink speed in Mbps")
    rtt: int = Field(default=50, ge=0, description="Round-trip time in ms")

    # Data saver
    save_data: bool = Field(default=False, description="Data saver mode enabled")


# ============================================================================
# DEVICE SENSORS
# ============================================================================


class AccelerometerConfig(BaseModel):
    """Accelerometer sensor configuration."""

    enabled: bool = Field(default=False, description="Enable accelerometer spoofing")
    x: float = Field(default=0.0, description="X-axis acceleration (m/s^2)")
    y: float = Field(default=9.8, description="Y-axis acceleration (gravity)")
    z: float = Field(default=0.0, description="Z-axis acceleration")
    add_noise: bool = Field(default=True, description="Add realistic noise")
    noise_amplitude: float = Field(default=0.1, ge=0, le=1, description="Noise amplitude")


class GyroscopeConfig(BaseModel):
    """Gyroscope sensor configuration."""

    enabled: bool = Field(default=False, description="Enable gyroscope spoofing")
    x: float = Field(default=0.0, description="X-axis rotation rate (rad/s)")
    y: float = Field(default=0.0, description="Y-axis rotation rate")
    z: float = Field(default=0.0, description="Z-axis rotation rate")
    add_noise: bool = Field(default=True, description="Add realistic noise")
    noise_amplitude: float = Field(default=0.01, ge=0, le=0.1, description="Noise amplitude")


class MagnetometerConfig(BaseModel):
    """Magnetometer sensor configuration."""

    enabled: bool = Field(default=False, description="Enable magnetometer spoofing")
    x: float = Field(default=0.0, description="X-axis magnetic field (microtesla)")
    y: float = Field(default=0.0, description="Y-axis magnetic field")
    z: float = Field(default=-45.0, description="Z-axis magnetic field")


class SensorsConfig(BaseModel):
    """
    Device Sensors Configuration.

    Controls Accelerometer, Gyroscope, and Magnetometer APIs.
    These are typically only present on mobile devices.
    """

    enabled: bool = Field(default=False, description="Enable sensor spoofing")

    accelerometer: AccelerometerConfig = Field(default_factory=AccelerometerConfig)
    gyroscope: GyroscopeConfig = Field(default_factory=GyroscopeConfig)
    magnetometer: MagnetometerConfig = Field(default_factory=MagnetometerConfig)

    # Device motion/orientation events
    device_motion_enabled: bool = Field(default=False, description="Enable DeviceMotionEvent")
    device_orientation_enabled: bool = Field(default=False, description="Enable DeviceOrientationEvent")


# ============================================================================
# PREFERENCES (prefers-* Media Queries)
# ============================================================================


class PreferencesConfig(BaseModel):
    """
    User Preferences Configuration.

    Controls CSS media query results for prefers-* queries.
    These reveal user preferences and system settings.
    """

    enabled: bool = Field(default=True, description="Enable preferences spoofing")

    # Color scheme
    color_scheme: Literal["light", "dark", "no-preference"] = Field(
        default="light", description="Preferred color scheme"
    )

    # Motion preferences
    reduced_motion: Literal["no-preference", "reduce"] = Field(
        default="no-preference", description="Reduced motion preference"
    )

    # Contrast
    contrast: Literal["no-preference", "more", "less", "custom"] = Field(
        default="no-preference", description="Contrast preference"
    )

    # Transparency
    reduced_transparency: Literal["no-preference", "reduce"] = Field(
        default="no-preference", description="Reduced transparency preference"
    )

    # Forced colors (Windows high contrast)
    forced_colors: Literal["none", "active"] = Field(
        default="none", description="Forced colors mode"
    )

    # Reduced data
    reduced_data: Literal["no-preference", "reduce"] = Field(
        default="no-preference", description="Reduced data preference"
    )


# ============================================================================
# PERMISSIONS API
# ============================================================================


PermissionState = Literal["prompt", "granted", "denied"]


class PermissionsConfig(BaseModel):
    """
    Permissions API Configuration.

    Controls navigator.permissions.query() responses.
    Inconsistent permissions can be a fingerprinting vector.
    """

    enabled: bool = Field(default=True, description="Enable Permissions API spoofing")

    # Core permissions
    geolocation: PermissionState = Field(default="prompt")
    notifications: PermissionState = Field(default="prompt")
    push: PermissionState = Field(default="prompt")
    midi: PermissionState = Field(default="granted")
    camera: PermissionState = Field(default="prompt")
    microphone: PermissionState = Field(default="prompt")

    # Clipboard
    clipboard_read: PermissionState = Field(default="prompt")
    clipboard_write: PermissionState = Field(default="granted")

    # Storage
    persistent_storage: PermissionState = Field(default="prompt")

    # Screen
    screen_wake_lock: PermissionState = Field(default="prompt")

    # Sensors
    accelerometer: PermissionState = Field(default="granted")
    gyroscope: PermissionState = Field(default="granted")
    magnetometer: PermissionState = Field(default="granted")
    ambient_light_sensor: PermissionState = Field(default="granted")


# ============================================================================
# DRM / EME
# ============================================================================


class DRMConfig(BaseModel):
    """
    Digital Rights Management (EME) Configuration.

    Controls requestMediaKeySystemAccess() behavior.
    DRM capabilities can fingerprint browser/OS combinations.
    """

    enabled: bool = Field(default=True, description="Enable DRM spoofing")

    # DRM Systems
    widevine_enabled: bool = Field(default=True, description="Widevine CDM support")
    widevine_level: Literal["L1", "L2", "L3"] = Field(
        default="L1", description="Widevine security level"
    )

    playready_enabled: bool = Field(default=False, description="PlayReady support (Windows)")
    fairplay_enabled: bool = Field(default=False, description="FairPlay support (macOS/iOS)")
    clearkey_enabled: bool = Field(default=True, description="ClearKey support")

    # Robustness levels
    video_robustness: str = Field(default="SW_SECURE_CRYPTO", description="Video robustness level")
    audio_robustness: str = Field(default="SW_SECURE_CRYPTO", description="Audio robustness level")


# ============================================================================
# SPEECH SYNTHESIS
# ============================================================================


class SpeechVoice(BaseModel):
    """A single speech synthesis voice."""

    name: str = Field(..., description="Voice name")
    lang: str = Field(..., description="Voice language code")
    local_service: bool = Field(default=True, description="Is local voice")
    default: bool = Field(default=False, description="Is default voice")
    voice_uri: str | None = Field(default=None, description="Voice URI")


class SpeechSynthesisConfig(BaseModel):
    """
    Speech Synthesis API Configuration.

    Controls speechSynthesis.getVoices() results.
    Available voices are OS-specific and can fingerprint the system.
    """

    enabled: bool = Field(default=True, description="Enable Speech API spoofing")
    preset_id: str | None = Field(default=None, description="Use a preset voice configuration")

    # Voice list
    voices: list[SpeechVoice] = Field(
        default_factory=lambda: [
            SpeechVoice(name="Microsoft David - English (United States)", lang="en-US", default=True),
            SpeechVoice(name="Microsoft Zira - English (United States)", lang="en-US"),
            SpeechVoice(name="Microsoft Mark - English (United States)", lang="en-US"),
        ],
        description="Available voices",
    )

    # Auto-match voices to OS
    match_os: bool = Field(default=True, description="Auto-select voices based on OS setting")


# ============================================================================
# PRIVACY MODE DETECTION
# ============================================================================


class PrivacyModeConfig(BaseModel):
    """
    Privacy/Incognito Mode Detection Bypass.

    Websites can detect private browsing mode through various
    techniques. This helps bypass those detection methods.
    """

    enabled: bool = Field(default=True, description="Enable privacy mode bypass")

    # Detection bypass methods
    hide_reduced_storage: bool = Field(
        default=True, description="Hide reduced storage quota (common incognito indicator)"
    )
    fake_storage_estimate: bool = Field(
        default=True, description="Fake navigator.storage.estimate() results"
    )
    fake_storage_quota_bytes: int = Field(
        default=10737418240, description="Fake storage quota in bytes (default 10GB)"
    )
    fake_storage_usage_bytes: int = Field(
        default=0, description="Fake storage usage in bytes"
    )

    # IndexedDB behavior
    normalize_indexeddb: bool = Field(
        default=True, description="Normalize IndexedDB behavior"
    )

    # Service Worker behavior
    normalize_service_workers: bool = Field(
        default=True, description="Normalize Service Worker registration"
    )


# ============================================================================
# DISPLAY CONFIGURATION
# ============================================================================


class DisplayConfig(BaseModel):
    """
    Display/Screen Properties Configuration.

    Controls screen.colorDepth, screen.pixelDepth, and
    related display properties used for fingerprinting.
    """

    enabled: bool = Field(default=False, description="Enable display property spoofing")

    # Color depth
    color_depth: int = Field(default=24, description="Screen color depth in bits")
    pixel_depth: int = Field(default=24, description="Screen pixel depth in bits")

    # Color gamut
    color_gamut: Literal["srgb", "p3", "rec2020"] = Field(
        default="srgb", description="Display color gamut"
    )

    # HDR support
    hdr_enabled: bool = Field(default=False, description="HDR display support")
    dynamic_range: Literal["standard", "high"] = Field(
        default="standard", description="Dynamic range support"
    )

    @field_validator("color_depth", "pixel_depth")
    @classmethod
    def validate_depth(cls, v: int) -> int:
        valid_values = [8, 15, 16, 24, 30, 32, 48]
        if v not in valid_values:
            # Find closest valid value
            closest = min(valid_values, key=lambda x: abs(x - v))
            return closest
        return v


# ============================================================================
# DNS CONFIGURATION
# ============================================================================


class DNSConfig(BaseModel):
    """
    DNS Configuration.

    Controls DNS resolution behavior including DNS-over-HTTPS.
    Note: Some settings require browser-level configuration.
    """

    enabled: bool = Field(default=False, description="Enable DNS configuration")

    # Resolver mode
    resolver: Literal["system", "custom", "doh"] = Field(
        default="system", description="DNS resolver mode"
    )

    # Custom DNS servers (for 'custom' mode)
    custom_servers: list[str] = Field(
        default_factory=lambda: ["8.8.8.8", "8.8.4.4"],
        description="Custom DNS server addresses",
    )

    # DNS-over-HTTPS settings
    doh_enabled: bool = Field(default=False, description="Enable DNS-over-HTTPS")
    doh_provider: Literal["cloudflare", "google", "quad9", "custom"] = Field(
        default="cloudflare", description="DoH provider"
    )
    doh_url: str | None = Field(
        default=None, description="Custom DoH URL (for 'custom' provider)"
    )

    # Privacy
    prevent_dns_leak: bool = Field(default=True, description="Prevent DNS leak through WebRTC")


# ============================================================================
# HARDWARE NOISE UNIFICATION
# ============================================================================


class HardwareNoiseConfig(BaseModel):
    """
    Unified Hardware Noise Configuration.

    Applies consistent noise across all hardware APIs to
    prevent fingerprint correlation attacks.
    """

    enabled: bool = Field(default=True, description="Enable unified hardware noise")

    # Noise levels for each API (0 = off, higher = more noise)
    canvas_noise: float = Field(default=0.0001, ge=0, le=0.01, description="Canvas noise level")
    webgl_noise: float = Field(default=0.0001, ge=0, le=0.01, description="WebGL noise level")
    audio_noise: float = Field(default=0.0001, ge=0, le=0.01, description="AudioContext noise level")
    webgpu_noise: float = Field(default=0.0001, ge=0, le=0.01, description="WebGPU noise level")
    clientrects_noise: float = Field(default=0.1, ge=0, le=2.0, description="ClientRects noise level")

    # Consistency
    use_session_seed: bool = Field(
        default=True, description="Use consistent seed per session"
    )
    use_profile_seed: bool = Field(
        default=True, description="Use profile's fingerprint seed"
    )


# ============================================================================
# MEDIA CODECS
# ============================================================================


class MediaCodecsConfig(BaseModel):
    """
    Media Codec Support Configuration.

    Controls canPlayType() and MediaCapabilities API results.
    Codec support varies by browser and OS.
    """

    enabled: bool = Field(default=False, description="Enable codec spoofing")
    preset_id: str | None = Field(default=None, description="Use a preset codec configuration")

    # Video codecs
    h264_supported: bool = Field(default=True, description="H.264/AVC support")
    h265_supported: bool = Field(default=False, description="H.265/HEVC support")
    vp8_supported: bool = Field(default=True, description="VP8 support")
    vp9_supported: bool = Field(default=True, description="VP9 support")
    av1_supported: bool = Field(default=True, description="AV1 support")

    # Audio codecs
    aac_supported: bool = Field(default=True, description="AAC support")
    opus_supported: bool = Field(default=True, description="Opus support")
    vorbis_supported: bool = Field(default=True, description="Vorbis support")
    mp3_supported: bool = Field(default=True, description="MP3 support")
    flac_supported: bool = Field(default=True, description="FLAC support")


# ============================================================================
# KEYBOARD LAYOUT
# ============================================================================


class KeyboardLayoutConfig(BaseModel):
    """
    Keyboard Layout Configuration.

    Controls navigator.keyboard API (if available).
    Keyboard layout can reveal locale information.
    """

    enabled: bool = Field(default=False, description="Enable keyboard layout spoofing")

    layout: str = Field(default="US", description="Keyboard layout name")
    language: str = Field(default="en", description="Keyboard language")


# ============================================================================
# COOKIE ROBOT
# ============================================================================


class CookieRobotConfig(BaseModel):
    """
    Cookie Robot / Profile Warming Configuration.

    Automatically visits websites to accumulate cookies and
    browsing history, making the profile appear more human.
    """

    enabled: bool = Field(default=False, description="Enable cookie robot")

    # Warming behavior
    auto_warm_on_create: bool = Field(
        default=False, description="Automatically warm new profiles"
    )
    warm_on_schedule: bool = Field(
        default=False, description="Warm profiles on a schedule"
    )
    warm_interval_hours: int = Field(
        default=24, ge=1, le=168, description="Hours between warming sessions"
    )

    # Site selection
    use_default_sites: bool = Field(default=True, description="Use default warming sites")
    custom_sites: list[str] = Field(
        default_factory=list, description="Additional custom sites to visit"
    )
    sites_per_session: int = Field(
        default=10, ge=1, le=50, description="Number of sites per warming session"
    )

    # Behavior simulation
    simulate_human_behavior: bool = Field(
        default=True, description="Simulate human browsing behavior"
    )
    scroll_pages: bool = Field(default=True, description="Scroll through pages")
    click_random_links: bool = Field(default=False, description="Click random links")
    min_time_per_site: int = Field(default=10, ge=5, le=300, description="Min seconds per site")
    max_time_per_site: int = Field(default=60, ge=10, le=600, description="Max seconds per site")

    # Categories to include
    categories: list[str] = Field(
        default_factory=lambda: ["search", "social", "shopping", "video", "news"],
        description="Site categories to include",
    )


# ============================================================================
# TLS FINGERPRINT
# ============================================================================


class TLSFingerprintConfig(BaseModel):
    """
    TLS/JA3/JA4 Fingerprint Configuration.

    Note: Full TLS fingerprint spoofing requires browser-level
    modifications. This configures the preset to match.
    """

    enabled: bool = Field(default=False, description="Enable TLS fingerprint matching")
    preset_id: str | None = Field(default=None, description="TLS fingerprint preset to use")

    # Target browser for consistency
    target_browser: Literal["chrome", "firefox", "safari", "edge"] = Field(
        default="chrome", description="Target browser for TLS fingerprint"
    )
    target_version: str = Field(default="131", description="Target browser version")
    target_os: Literal["windows", "macos", "linux", "android", "ios"] = Field(
        default="windows", description="Target OS for TLS fingerprint"
    )


# ============================================================================
# MASTER CONFIGURATION
# ============================================================================


class AdvancedFeaturesConfig(BaseModel):
    """
    Master configuration for all advanced anti-detection features.

    This combines all feature configurations into a single schema
    that is stored in profile.config_json.advanced.
    """

    # Schema version for future migrations
    version: int = Field(default=1, description="Config schema version")

    # ===== Identity & Detection =====
    client_hints: ClientHintsConfig = Field(default_factory=ClientHintsConfig)
    automation: AutomationMaskingConfig = Field(default_factory=AutomationMaskingConfig)
    tls_fingerprint: TLSFingerprintConfig = Field(default_factory=TLSFingerprintConfig)

    # ===== Graphics & Hardware =====
    webgpu: WebGPUConfig = Field(default_factory=WebGPUConfig)
    display: DisplayConfig = Field(default_factory=DisplayConfig)
    hardware_noise: HardwareNoiseConfig = Field(default_factory=HardwareNoiseConfig)

    # ===== Device APIs =====
    battery: BatteryConfig = Field(default_factory=BatteryConfig)
    network_info: NetworkInfoConfig = Field(default_factory=NetworkInfoConfig)
    sensors: SensorsConfig = Field(default_factory=SensorsConfig)

    # ===== Media & Content =====
    speech_synthesis: SpeechSynthesisConfig = Field(default_factory=SpeechSynthesisConfig)
    drm: DRMConfig = Field(default_factory=DRMConfig)
    media_codecs: MediaCodecsConfig = Field(default_factory=MediaCodecsConfig)
    keyboard_layout: KeyboardLayoutConfig = Field(default_factory=KeyboardLayoutConfig)

    # ===== Permissions & Privacy =====
    permissions: PermissionsConfig = Field(default_factory=PermissionsConfig)
    privacy_mode: PrivacyModeConfig = Field(default_factory=PrivacyModeConfig)
    preferences: PreferencesConfig = Field(default_factory=PreferencesConfig)

    # ===== Security & Network =====
    port_scan_protection: PortScanProtectionConfig = Field(default_factory=PortScanProtectionConfig)
    dns: DNSConfig = Field(default_factory=DNSConfig)

    # ===== Automation & Tools =====
    cookie_robot: CookieRobotConfig = Field(default_factory=CookieRobotConfig)

    class Config:
        extra = "allow"  # Allow extra fields for forward compatibility


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================


def get_default_advanced_config(
    os_type: str = "windows",
    browser_type: str = "chrome",
    is_mobile: bool = False,
) -> AdvancedFeaturesConfig:
    """
    Get platform-appropriate default advanced configuration.

    Args:
        os_type: Operating system (windows, macos, linux, android, ios)
        browser_type: Browser type (chrome, firefox, safari, edge)
        is_mobile: Whether this is a mobile device

    Returns:
        AdvancedFeaturesConfig with platform-appropriate defaults
    """
    config = AdvancedFeaturesConfig()

    # Mobile adjustments
    if is_mobile:
        config.client_hints.mobile = True
        config.sensors.enabled = True
        config.sensors.accelerometer.enabled = True
        config.sensors.gyroscope.enabled = True
        config.sensors.device_motion_enabled = True
        config.sensors.device_orientation_enabled = True
        config.battery.charging = False
        config.battery.level = 0.85

    # OS-specific adjustments
    if os_type == "windows":
        config.client_hints.platform = "Windows"
        config.client_hints.platform_version = "15.0.0"
        config.drm.playready_enabled = True
        config.drm.fairplay_enabled = False
        config.speech_synthesis.voices = [
            SpeechVoice(name="Microsoft David - English (United States)", lang="en-US", default=True),
            SpeechVoice(name="Microsoft Zira - English (United States)", lang="en-US"),
        ]

    elif os_type == "macos":
        config.client_hints.platform = "macOS"
        config.client_hints.platform_version = "14.2.1"
        config.client_hints.architecture = "arm"
        config.drm.fairplay_enabled = True
        config.drm.playready_enabled = False
        config.media_codecs.h265_supported = True
        config.speech_synthesis.voices = [
            SpeechVoice(name="Samantha", lang="en-US", default=True),
            SpeechVoice(name="Alex", lang="en-US"),
        ]

    elif os_type == "linux":
        config.client_hints.platform = "Linux"
        config.client_hints.platform_version = "6.5.0"
        config.drm.widevine_level = "L3"
        config.speech_synthesis.voices = [
            SpeechVoice(name="English (America)", lang="en-US", default=True),
        ]

    elif os_type == "android":
        config.client_hints.platform = "Android"
        config.client_hints.platform_version = "14"
        config.client_hints.mobile = True
        config.sensors.enabled = True
        config.speech_synthesis.voices = [
            SpeechVoice(name="English United States", lang="en-US", default=True),
        ]

    elif os_type == "ios":
        config.client_hints.platform = "iOS"
        config.client_hints.platform_version = "17.0"
        config.client_hints.mobile = True
        config.drm.fairplay_enabled = True
        config.sensors.enabled = True

    # Browser-specific adjustments
    if browser_type == "firefox":
        # Firefox has limited Client Hints support
        config.client_hints.brands = [
            ClientHintsBrand(brand="Not A(Brand", version="99"),
            ClientHintsBrand(brand="Firefox", version="122"),
        ]

    elif browser_type == "safari":
        # Safari doesn't support Client Hints
        config.client_hints.enabled = False
        config.webgpu.enabled = False  # Safari WebGPU is different

    return config


def validate_advanced_config(config: dict[str, Any] | None) -> tuple[dict[str, Any] | None, list[str], list[str]]:
    """
    Validate an advanced features configuration.

    Args:
        config: Raw config dictionary

    Returns:
        Tuple of (validated_config, errors, warnings)
    """
    if config is None:
        return None, [], []

    errors = []
    warnings = []

    try:
        validated = AdvancedFeaturesConfig.model_validate(config)

        # Check for consistency issues
        if validated.client_hints.enabled:
            # Mobile flag should match sensors
            if validated.client_hints.mobile and not validated.sensors.enabled:
                warnings.append(
                    "Mobile Client Hints enabled but sensors are disabled. "
                    "Mobile devices typically have sensor access."
                )

            # Platform should match sensor availability
            if validated.client_hints.platform in ["Windows", "macOS", "Linux"]:
                if validated.sensors.accelerometer.enabled or validated.sensors.gyroscope.enabled:
                    warnings.append(
                        f"Desktop platform '{validated.client_hints.platform}' typically doesn't have "
                        "accelerometer/gyroscope sensors."
                    )

        # Check DRM consistency
        if validated.drm.enabled:
            if validated.drm.fairplay_enabled and validated.client_hints.platform not in ["macOS", "iOS"]:
                warnings.append("FairPlay DRM is only available on Apple platforms.")

            if validated.drm.playready_enabled and validated.client_hints.platform != "Windows":
                warnings.append("PlayReady DRM is primarily available on Windows.")

        # Check battery consistency
        if validated.battery.enabled:
            if validated.battery.charging and validated.battery.level < 1.0 and validated.battery.charging_time == 0:
                warnings.append(
                    "Battery is charging but not full, yet charging_time is 0. "
                    "Consider setting a realistic charging_time."
                )

        return validated.model_dump(), errors, warnings

    except Exception as e:
        errors.append(f"Advanced config validation failed: {str(e)}")
        return config, errors, warnings
