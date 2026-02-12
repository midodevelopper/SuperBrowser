"""
Profile API Schemas

Pydantic models for profile-related API requests and responses.
Includes comprehensive config_json schema validation.
"""

from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator, model_validator


# ============================================================================
# Config JSON Schema Models
# ============================================================================


class ViewportConfig(BaseModel):
    """Viewport/screen configuration."""

    width: int = Field(default=1920, ge=320, le=7680, description="Screen width in pixels")
    height: int = Field(default=1080, ge=240, le=4320, description="Screen height in pixels")
    devicePixelRatio: float = Field(default=1.0, ge=0.5, le=4.0, description="Device pixel ratio")


class NavigatorConfig(BaseModel):
    """Navigator properties configuration."""

    platform: str = Field(
        default="Win32",
        description="Navigator platform",
    )
    hardware_concurrency: int = Field(default=8, ge=1, le=128, description="CPU cores")
    device_memory: float = Field(default=8, description="Device memory in GB")
    do_not_track: bool = Field(default=False, description="Do Not Track header")
    languages: list[str] = Field(default=["en-US", "en"], description="Browser languages")
    fill_language_based_on_ip: bool = Field(default=False, description="Auto-fill language from IP (not yet implemented)")

    @field_validator("platform")
    @classmethod
    def validate_platform(cls, v: str) -> str:
        valid_platforms = [
            "Win32", "Win64", "MacIntel", "Linux x86_64", "Linux i686",
            "Linux armv81", "Linux armv7l", "iPhone", "iPad",
        ]
        if v not in valid_platforms:
            # Allow custom values but they might cause detection
            pass
        return v

    @field_validator("device_memory")
    @classmethod
    def validate_device_memory(cls, v: float) -> float:
        valid_values = [0.25, 0.5, 1, 2, 4, 8, 16, 32, 64, 128]
        if v not in valid_values:
            # Find closest valid value
            closest = min(valid_values, key=lambda x: abs(x - v))
            return closest
        return v


class GeolocationConfig(BaseModel):
    """Geolocation configuration."""

    enabled: bool = Field(default=False, description="Enable geolocation")
    behaviour: Literal["prompt", "allow", "block"] = Field(default="prompt", description="Permission behaviour")
    fill_based_on_ip: bool = Field(default=False, description="Auto-fill from IP (not yet implemented)")
    latitude: float | None = Field(default=None, ge=-90, le=90, description="Latitude")
    longitude: float | None = Field(default=None, ge=-180, le=180, description="Longitude")
    accuracy: float = Field(default=100, ge=1, le=10000, description="Accuracy in meters")


class WebRTCConfig(BaseModel):
    """WebRTC configuration."""

    enabled: bool = Field(default=True, description="Enable WebRTC alterations")
    mode: Literal["real", "basic_alter", "sdp_munge", "disabled"] = Field(
        default="basic_alter",
        description="WebRTC protection mode",
    )
    public_ip: str | None = Field(default=None, description="Override public IP")
    local_ip: str | None = Field(default=None, description="Override local IP")


class WebGLConfig(BaseModel):
    """WebGL configuration."""

    enabled: bool = Field(default=True, description="Enable WebGL spoofing")
    vendor_override: bool = Field(default=True, description="Override vendor")
    renderer_override: bool = Field(default=True, description="Override renderer")
    vendor: str = Field(default="Google Inc. (NVIDIA)", description="WebGL vendor")
    renderer: str = Field(default="", description="WebGL renderer")
    unmasked_vendor: str = Field(default="NVIDIA Corporation", description="Unmasked vendor")
    unmasked_renderer: str = Field(default="", description="Unmasked renderer (GPU model)")
    shader_noise: bool = Field(default=True, description="Add shader noise")
    noise_intensity: float = Field(default=0.0001, ge=0, le=0.1, description="Noise intensity")


class CanvasConfig(BaseModel):
    """Canvas configuration."""

    enabled: bool = Field(default=True, description="Enable canvas protection")
    mode: Literal["noise", "off", "block"] = Field(default="noise", description="Canvas mode")


class AudioConfig(BaseModel):
    """Audio context configuration."""

    enabled: bool = Field(default=True, description="Enable audio protection")
    mode: Literal["noise", "off"] = Field(default="noise", description="Audio mode")


class WebGLImageConfig(BaseModel):
    """WebGL image configuration."""

    enabled: bool = Field(default=True, description="Enable WebGL image protection")
    mode: Literal["noise", "off"] = Field(default="noise", description="WebGL image mode")


class WebGLMetadataConfig(BaseModel):
    """WebGL metadata configuration."""

    enabled: bool = Field(default=True, description="Enable WebGL metadata protection")
    mode: Literal["noise", "off"] = Field(default="noise", description="WebGL metadata mode")


class FontsConfig(BaseModel):
    """Fonts configuration."""

    masking_enabled: bool = Field(default=True, description="Enable font masking")
    unicode_glyphs_protection: bool = Field(default=False, description="Protect unicode glyphs")
    font_count: int = Field(default=50, ge=0, le=500, description="Number of fonts to report")


class MediaConfig(BaseModel):
    """Media devices configuration."""

    mask_devices: bool = Field(default=True, description="Mask media devices")
    microphones: int = Field(default=1, ge=0, le=10, description="Number of microphones")
    cameras: int = Field(default=1, ge=0, le=10, description="Number of cameras")
    speakers: int = Field(default=1, ge=0, le=10, description="Number of speakers")


class ClientRectsConfig(BaseModel):
    """ClientRects configuration."""

    enabled: bool = Field(default=True, description="Enable ClientRects noise")
    noise_level: float = Field(default=0.1, ge=0, le=2.0, description="Noise level")


class BrowserFeaturesConfig(BaseModel):
    """Browser features configuration."""

    allow_webcam_access: bool = Field(default=False, description="Allow webcam access")
    active_session_lock: bool = Field(default=True, description="Lock profile during session")
    show_profile_name: bool = Field(default=False, description="Show profile name in browser")


class ProxyConfig(BaseModel):
    """Proxy configuration."""

    server: str | None = Field(default=None, description="Proxy server URL")
    username: str | None = Field(default=None, description="Proxy username")
    password: str | None = Field(default=None, description="Proxy password")


class ProfileConfigSchema(BaseModel):
    """
    Complete profile configuration schema.

    This validates the config_json field structure to ensure
    proper format before saving to database.
    """

    # Config version for migrations
    config_version: int = Field(default=1, description="Config schema version")

    # Browser identity
    operating_system: str = Field(
        default="win11",
        description="Operating system (metadata only - not used for validation yet)",
    )
    user_agent: str | None = Field(default=None, min_length=10, description="User agent string")
    locale: str = Field(default="en-US", description="Browser locale")
    timezone_id: str | None = Field(default=None, description="IANA timezone ID")
    fill_timezone_based_on_ip: bool = Field(default=False, description="Auto-fill timezone from IP (not yet implemented)")
    fingerprint_seed: str | None = Field(default=None, description="Seed for deterministic fingerprint")

    # Nested configurations
    viewport: ViewportConfig = Field(default_factory=ViewportConfig)
    navigator: NavigatorConfig = Field(default_factory=NavigatorConfig)
    geolocation: GeolocationConfig = Field(default_factory=GeolocationConfig)
    webrtc: WebRTCConfig = Field(default_factory=WebRTCConfig)
    webgl: WebGLConfig = Field(default_factory=WebGLConfig)
    canvas: CanvasConfig = Field(default_factory=CanvasConfig)
    audio: AudioConfig = Field(default_factory=AudioConfig)
    webgl_image: WebGLImageConfig = Field(default_factory=WebGLImageConfig)
    webgl_metadata: WebGLMetadataConfig = Field(default_factory=WebGLMetadataConfig)
    fonts: FontsConfig = Field(default_factory=FontsConfig)
    media: MediaConfig = Field(default_factory=MediaConfig)
    clientrects: ClientRectsConfig = Field(default_factory=ClientRectsConfig)
    browser_features: BrowserFeaturesConfig = Field(default_factory=BrowserFeaturesConfig)
    proxy: ProxyConfig = Field(default_factory=ProxyConfig)

    # Additional fields that may be present
    storage_state: str | None = Field(default=None, description="Path to storage state file")
    channel: str | None = Field(default=None, description="Browser channel (e.g., 'chrome')")
    chromium_args: list[str] | None = Field(default=None, description="Additional Chromium args")
    permissions: list[str] | None = Field(default=None, description="Browser permissions")
    extra_http_headers: dict[str, str] | None = Field(default=None, description="Extra HTTP headers")
    ignore_https_errors: bool = Field(default=False, description="Ignore HTTPS errors")
    extensions: list[Any] | None = Field(default=None, description="Extension configurations")

    class Config:
        extra = "allow"  # Allow extra fields for forward compatibility

    @model_validator(mode="after")
    def validate_consistency(self) -> "ProfileConfigSchema":
        """Validate configuration consistency."""
        warnings = []

        # Check OS/Platform consistency
        os_platform_map = {
            "win10": ["Win32", "Win64"],
            "win11": ["Win32", "Win64"],
            "macos14": ["MacIntel"],
            "macos13": ["MacIntel"],
            "macos12": ["MacIntel"],
            "linux": ["Linux x86_64", "Linux i686", "Linux armv81", "Linux armv7l"],
            "android14": ["Linux armv81", "Linux armv7l"],
            "android13": ["Linux armv81", "Linux armv7l"],
            "ios17": ["iPhone", "iPad"],
            "ios16": ["iPhone", "iPad"],
        }

        expected_platforms = os_platform_map.get(self.operating_system, [])
        if expected_platforms and self.navigator.platform not in expected_platforms:
            # This is a warning, not an error - allow but log
            pass

        # Check WebGL vendor consistency
        vendor_map = {
            "Google Inc. (NVIDIA)": ["NVIDIA Corporation"],
            "Google Inc. (Intel)": ["Intel Inc."],
            "Google Inc. (AMD)": ["ATI Technologies Inc.", "AMD"],
            "Google Inc. (Apple)": ["Apple Inc."],
            "Intel Inc.": ["Intel Inc."],
            "Apple Inc.": ["Apple Inc."],
        }

        if self.webgl.enabled and self.webgl.vendor_override:
            expected_unmasked = vendor_map.get(self.webgl.vendor, [])
            if expected_unmasked and self.webgl.unmasked_vendor not in expected_unmasked:
                # Warning but allow
                pass

        return self


def validate_profile_config(config: dict[str, Any] | None) -> tuple[dict[str, Any] | None, list[str], list[str]]:
    """
    Validate a profile config dictionary.

    Performs comprehensive consistency checks:
    - OS/Platform consistency
    - User-Agent/OS consistency
    - WebGL vendor/unmasked_vendor consistency
    - Canvas/Audio mode warnings
    - Media device sanity checks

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
        # Validate against schema
        validated = ProfileConfigSchema.model_validate(config)

        # ===== OS/Platform Consistency Check =====
        os_platform_map = {
            "win10": ["Win32", "Win64"],
            "win11": ["Win32", "Win64"],
            "macos14": ["MacIntel"],
            "macos13": ["MacIntel"],
            "macos12": ["MacIntel"],
            "macos": ["MacIntel"],
            "linux": ["Linux x86_64", "Linux i686", "Linux armv81", "Linux armv7l"],
            "android14": ["Linux armv81", "Linux armv7l"],
            "android13": ["Linux armv81", "Linux armv7l"],
            "android": ["Linux armv81", "Linux armv7l"],
            "ios17": ["iPhone", "iPad"],
            "ios16": ["iPhone", "iPad"],
            "ios": ["iPhone", "iPad"],
        }

        os_val = config.get("operating_system", "")
        platform_val = config.get("navigator", {}).get("platform", "")
        expected_platforms = os_platform_map.get(os_val, [])

        if expected_platforms and platform_val and platform_val not in expected_platforms:
            warnings.append(
                f"Platform '{platform_val}' is inconsistent with operating_system '{os_val}'. "
                f"Expected one of: {expected_platforms}. This may cause detection."
            )

        # ===== User-Agent/OS Consistency Check =====
        user_agent = config.get("user_agent", "")
        if user_agent and os_val:
            ua_os_patterns = {
                "win10": ["Windows NT 10.0"],
                "win11": ["Windows NT 10.0"],  # Win11 uses same NT version
                "macos14": ["Mac OS X 10_15", "Macintosh", "Intel Mac"],
                "macos13": ["Mac OS X 10_15", "Macintosh", "Intel Mac"],
                "macos12": ["Mac OS X 10_15", "Macintosh", "Intel Mac"],
                "macos": ["Mac OS X", "Macintosh"],
                "linux": ["Linux", "X11"],
                "android14": ["Android 14", "Android"],
                "android13": ["Android 13", "Android"],
                "android": ["Android"],
                "ios17": ["iPhone", "iPad", "iOS"],
                "ios16": ["iPhone", "iPad", "iOS"],
                "ios": ["iPhone", "iPad", "iOS"],
            }

            expected_ua_patterns = ua_os_patterns.get(os_val, [])
            if expected_ua_patterns:
                ua_matches = any(pattern in user_agent for pattern in expected_ua_patterns)
                if not ua_matches:
                    warnings.append(
                        f"User-Agent doesn't contain expected OS indicators for '{os_val}'. "
                        f"Expected patterns like: {expected_ua_patterns[:2]}... This is highly detectable."
                    )

        # ===== WebGL Vendor/Unmasked Vendor Consistency =====
        webgl = config.get("webgl", {})
        if webgl.get("enabled") and webgl.get("vendor_override"):
            vendor = webgl.get("vendor", "")
            unmasked_vendor = webgl.get("unmasked_vendor", "")

            vendor_map = {
                "Google Inc. (NVIDIA)": ["NVIDIA Corporation", "NVIDIA"],
                "Google Inc. (Intel)": ["Intel Inc.", "Intel"],
                "Google Inc. (AMD)": ["ATI Technologies Inc.", "AMD", "Advanced Micro Devices"],
                "Google Inc. (Apple)": ["Apple Inc.", "Apple"],
                "Intel Inc.": ["Intel Inc.", "Intel"],
                "Apple Inc.": ["Apple Inc.", "Apple"],
                "NVIDIA Corporation": ["NVIDIA Corporation", "NVIDIA"],
            }

            expected_unmasked = vendor_map.get(vendor, [])
            if expected_unmasked and unmasked_vendor:
                if not any(uv in unmasked_vendor for uv in expected_unmasked):
                    warnings.append(
                        f"WebGL vendor '{vendor}' is inconsistent with unmasked_vendor '{unmasked_vendor}'. "
                        f"Expected one containing: {expected_unmasked}. This is easily detectable."
                    )

            # Check renderer/unmasked_renderer basic consistency
            renderer = webgl.get("renderer", "")
            unmasked_renderer = webgl.get("unmasked_renderer", "")
            if renderer and unmasked_renderer:
                # Both should reference same GPU brand
                gpu_brands = ["NVIDIA", "GeForce", "RTX", "GTX", "Intel", "AMD", "Radeon", "Apple", "M1", "M2", "M3"]
                renderer_brand = next((b for b in gpu_brands if b.lower() in renderer.lower()), None)
                unmasked_brand = next((b for b in gpu_brands if b.lower() in unmasked_renderer.lower()), None)

                if renderer_brand and unmasked_brand:
                    # Normalize brand families
                    nvidia_brands = ["NVIDIA", "GeForce", "RTX", "GTX"]
                    amd_brands = ["AMD", "Radeon"]
                    apple_brands = ["Apple", "M1", "M2", "M3"]

                    def get_family(brand):
                        if brand in nvidia_brands:
                            return "NVIDIA"
                        if brand in amd_brands:
                            return "AMD"
                        if brand in apple_brands:
                            return "Apple"
                        return brand

                    if get_family(renderer_brand) != get_family(unmasked_brand):
                        warnings.append(
                            f"WebGL renderer brand mismatch: renderer contains '{renderer_brand}' "
                            f"but unmasked_renderer contains '{unmasked_brand}'. This is detectable."
                        )

        # ===== Canvas Mode Warning =====
        canvas = config.get("canvas", {})
        if canvas.get("mode") == "block":
            warnings.append(
                "Canvas mode 'block' may break websites and is easily detectable. "
                "Consider using 'noise' mode instead."
            )

        # ===== Audio Mode Warning =====
        audio = config.get("audio", {})
        if audio.get("enabled") and audio.get("mode") == "off":
            warnings.append(
                "Audio protection is enabled but mode is 'off'. "
                "Consider using 'noise' mode for better protection."
            )

        # ===== Media Device Sanity Checks =====
        media = config.get("media", {})
        if media.get("mask_devices"):
            speakers = media.get("speakers", 1)
            mics = media.get("microphones", 1)
            cameras = media.get("cameras", 1)

            if speakers == 0:
                warnings.append(
                    "Zero speakers is unusual and may be a fingerprint indicator."
                )

            if mics == 0 and cameras == 0 and speakers == 0:
                warnings.append(
                    "Zero media devices (no mic, camera, or speakers) is highly unusual "
                    "and may indicate automation. Consider adding at least 1 speaker."
                )

        # ===== WebRTC Mode Check =====
        webrtc = config.get("webrtc", {})
        if webrtc.get("enabled") and webrtc.get("mode") == "disabled":
            warnings.append(
                "WebRTC is completely disabled. Some websites may detect this. "
                "Consider using 'basic_alter' or 'sdp_munge' mode instead."
            )

        # ===== Geolocation Consistency =====
        geolocation = config.get("geolocation", {})
        if geolocation.get("enabled") and geolocation.get("behaviour") == "allow":
            lat = geolocation.get("latitude")
            lon = geolocation.get("longitude")
            if lat is None or lon is None:
                warnings.append(
                    "Geolocation is enabled with 'allow' behaviour but coordinates are not set. "
                    "Set latitude/longitude or change behaviour to 'prompt'."
                )

        # ===== Hardware Concurrency Check =====
        nav = config.get("navigator", {})
        hw_concurrency = nav.get("hardware_concurrency", 8)
        if hw_concurrency == 1:
            warnings.append(
                "hardware_concurrency of 1 is unusual for modern devices and may be detectable."
            )
        elif hw_concurrency > 64:
            warnings.append(
                f"hardware_concurrency of {hw_concurrency} is unusually high and may be detectable."
            )

        # ===== Device Memory Check =====
        device_memory = nav.get("device_memory", 8)
        if device_memory < 2:
            warnings.append(
                f"device_memory of {device_memory}GB is low for modern browsers and may be detectable."
            )

        # Return the validated dict
        return validated.model_dump(exclude_none=True, exclude_unset=False), errors, warnings

    except Exception as e:
        errors.append(f"Config validation failed: {str(e)}")
        return config, errors, warnings


def calculate_consistency_score(config: dict[str, Any] | None) -> dict[str, Any]:
    """
    Calculate a consistency score for a profile configuration.

    The score is based on:
    - OS/Platform consistency (25 points)
    - User-Agent/OS consistency (25 points)
    - WebGL vendor consistency (15 points)
    - Protection features enabled (20 points)
    - Realistic settings (15 points)

    Args:
        config: Profile configuration dictionary

    Returns:
        dict: Score breakdown with total score (0-100), grade, and details
    """
    if config is None:
        return {
            "total_score": 0,
            "grade": "F",
            "breakdown": {},
            "recommendations": ["No configuration provided"],
        }

    score = 0
    breakdown = {}
    recommendations = []

    # ===== OS/Platform Consistency (25 points) =====
    os_platform_score = 25
    os_platform_map = {
        "win10": ["Win32", "Win64"],
        "win11": ["Win32", "Win64"],
        "macos14": ["MacIntel"],
        "macos13": ["MacIntel"],
        "macos": ["MacIntel"],
        "linux": ["Linux x86_64", "Linux i686", "Linux armv81"],
        "android": ["Linux armv81", "Linux armv7l"],
        "ios": ["iPhone", "iPad"],
    }

    os_val = config.get("operating_system", "")
    platform_val = config.get("navigator", {}).get("platform", "")
    expected_platforms = os_platform_map.get(os_val, [])

    if expected_platforms and platform_val:
        if platform_val in expected_platforms:
            breakdown["os_platform"] = {"score": 25, "max": 25, "status": "consistent"}
        else:
            os_platform_score = 0
            breakdown["os_platform"] = {"score": 0, "max": 25, "status": "inconsistent"}
            recommendations.append(f"Platform '{platform_val}' doesn't match OS '{os_val}'")
    elif not os_val:
        os_platform_score = 15  # Partial - OS not specified
        breakdown["os_platform"] = {"score": 15, "max": 25, "status": "os_not_set"}
    else:
        breakdown["os_platform"] = {"score": 25, "max": 25, "status": "ok"}

    score += os_platform_score

    # ===== User-Agent/OS Consistency (25 points) =====
    ua_score = 25
    user_agent = config.get("user_agent", "")

    if user_agent and os_val:
        ua_os_patterns = {
            "win10": ["Windows NT 10.0"],
            "win11": ["Windows NT 10.0"],
            "macos": ["Mac OS X", "Macintosh"],
            "linux": ["Linux", "X11"],
            "android": ["Android"],
            "ios": ["iPhone", "iPad", "iOS"],
        }

        # Normalize os_val for matching
        os_key = os_val.rstrip("0123456789") if os_val else ""
        expected_patterns = ua_os_patterns.get(os_key, ua_os_patterns.get(os_val, []))

        if expected_patterns:
            if any(p in user_agent for p in expected_patterns):
                breakdown["ua_os"] = {"score": 25, "max": 25, "status": "consistent"}
            else:
                ua_score = 0
                breakdown["ua_os"] = {"score": 0, "max": 25, "status": "inconsistent"}
                recommendations.append("User-Agent doesn't match operating system")
        else:
            breakdown["ua_os"] = {"score": 25, "max": 25, "status": "ok"}
    elif not user_agent:
        ua_score = 20  # Using default UA is fine
        breakdown["ua_os"] = {"score": 20, "max": 25, "status": "default_ua"}
    else:
        breakdown["ua_os"] = {"score": 25, "max": 25, "status": "ok"}

    score += ua_score

    # ===== WebGL Vendor Consistency (15 points) =====
    webgl_score = 15
    webgl = config.get("webgl", {})

    if webgl.get("enabled") and webgl.get("vendor_override"):
        vendor = webgl.get("vendor", "")
        unmasked = webgl.get("unmasked_vendor", "")

        vendor_map = {
            "Google Inc. (NVIDIA)": ["NVIDIA"],
            "Google Inc. (Intel)": ["Intel"],
            "Google Inc. (AMD)": ["AMD", "ATI"],
            "Google Inc. (Apple)": ["Apple"],
        }

        expected = vendor_map.get(vendor, [])
        if expected and unmasked:
            if any(e in unmasked for e in expected):
                breakdown["webgl"] = {"score": 15, "max": 15, "status": "consistent"}
            else:
                webgl_score = 0
                breakdown["webgl"] = {"score": 0, "max": 15, "status": "inconsistent"}
                recommendations.append("WebGL vendor/unmasked_vendor mismatch")
        else:
            breakdown["webgl"] = {"score": 15, "max": 15, "status": "ok"}
    else:
        breakdown["webgl"] = {"score": 15, "max": 15, "status": "disabled_or_default"}

    score += webgl_score

    # ===== Protection Features (20 points) =====
    protection_score = 0
    protection_max = 20
    protections_enabled = 0

    # Canvas protection (4 points)
    canvas = config.get("canvas", {})
    if canvas.get("enabled", True) and canvas.get("mode") == "noise":
        protections_enabled += 4

    # Audio protection (4 points)
    audio = config.get("audio", {})
    if audio.get("enabled", True) and audio.get("mode") == "noise":
        protections_enabled += 4

    # WebRTC protection (4 points)
    webrtc = config.get("webrtc", {})
    if webrtc.get("enabled", True) and webrtc.get("mode") in ["basic_alter", "sdp_munge"]:
        protections_enabled += 4

    # Fonts masking (4 points)
    fonts = config.get("fonts", {})
    if fonts.get("masking_enabled", True):
        protections_enabled += 4

    # Media device masking (4 points)
    media = config.get("media", {})
    if media.get("mask_devices", True):
        protections_enabled += 4

    protection_score = protections_enabled
    breakdown["protections"] = {
        "score": protection_score,
        "max": protection_max,
        "status": "full" if protection_score == 20 else "partial",
    }

    if protection_score < 16:
        recommendations.append("Enable more fingerprint protections (canvas, audio, webrtc)")

    score += protection_score

    # ===== Realistic Settings (15 points) =====
    realistic_score = 15
    nav = config.get("navigator", {})

    hw_concurrency = nav.get("hardware_concurrency", 8)
    device_memory = nav.get("device_memory", 8)

    deductions = 0
    if hw_concurrency == 1:
        deductions += 5
        recommendations.append("hardware_concurrency of 1 is unusual")
    if hw_concurrency > 64:
        deductions += 5
        recommendations.append("hardware_concurrency over 64 is unusual")
    if device_memory < 2:
        deductions += 5
        recommendations.append("device_memory under 2GB is unusual for modern devices")

    # Zero media devices
    if media.get("mask_devices"):
        if media.get("speakers", 1) == 0 and media.get("microphones", 1) == 0 and media.get("cameras", 1) == 0:
            deductions += 5
            recommendations.append("Zero media devices is unusual")

    realistic_score = max(0, realistic_score - deductions)
    breakdown["realistic"] = {
        "score": realistic_score,
        "max": 15,
        "status": "ok" if realistic_score == 15 else "unusual_values",
    }

    score += realistic_score

    # ===== Calculate Grade =====
    if score >= 90:
        grade = "A"
    elif score >= 80:
        grade = "B"
    elif score >= 70:
        grade = "C"
    elif score >= 60:
        grade = "D"
    else:
        grade = "F"

    return {
        "total_score": score,
        "max_score": 100,
        "grade": grade,
        "breakdown": breakdown,
        "recommendations": recommendations[:5],  # Top 5 recommendations
    }


# ============================================================================
# Request Schemas
# ============================================================================


class ProfileCreateRequest(BaseModel):
    """Request schema for creating a profile."""

    name: str = Field(..., min_length=1, max_length=255, description="Profile display name")
    group_name: str | None = Field(None, max_length=255, description="Optional group for organization")
    tags: list[str] | None = Field(None, description="Tags for filtering/search")
    config: dict[str, Any] | None = Field(None, description="Profile configuration JSON")
    anti_detection_policy_id: str | None = Field(None, description="Anti-detection policy to apply")
    proxy: dict[str, Any] | None = Field(None, description="Proxy configuration")


class ProfileUpdateRequest(BaseModel):
    """Request schema for updating a profile."""

    name: str | None = Field(None, min_length=1, max_length=255)
    group_name: str | None = None
    tags: list[str] | None = None
    config: dict[str, Any] | None = None
    anti_detection_policy_id: str | None = None
    proxy: dict[str, Any] | None = None


class StartRequest(BaseModel):
    """Request schema for starting a profile."""

    open_urls: list[str] | None = Field(None, description="URLs to open on start")
    headless: bool = Field(False, description="Run in headless mode")


class CloneRequest(BaseModel):
    """Request schema for cloning a profile."""

    new_name: str | None = Field(None, min_length=1, max_length=255)
    copy_user_data_dir: bool = Field(False, description="Copy browser data directory")


# ============================================================================
# Response Schemas
# ============================================================================


class ProfileResponse(BaseModel):
    """Response schema for a profile."""

    id: str
    name: str
    group_name: str | None = None
    tags: list[str] | None = None
    config: dict[str, Any] | None = None
    engine_type: str = "playwright"
    user_data_dir: str
    anti_detection_policy_id: str | None = None
    created_at: int
    updated_at: int

    class Config:
        from_attributes = True


class PaginatedProfiles(BaseModel):
    """Paginated list of profiles."""

    items: list[ProfileResponse]
    total: int
    limit: int
    offset: int
    has_more: bool


class StartResponse(BaseModel):
    """Response for profile start operation."""

    run_id: str
    profile_id: str
    status: str = "starting"
    pid: int | None = None


class RunStatusResponse(BaseModel):
    """Response for profile run status."""

    profile_id: str
    run_id: str | None = None
    pid: int | None = None
    status: str  # stopped, starting, running, stopping, failed
    start_ts: int | None = None
    end_ts: int | None = None
    error_message: str | None = None


# ============================================================================
# Error Schemas
# ============================================================================


class ErrorDetail(BaseModel):
    """Standard error detail."""

    code: str
    message: str
    details: dict[str, Any] | None = None


class ErrorResponse(BaseModel):
    """Standard error response envelope."""

    error: ErrorDetail
