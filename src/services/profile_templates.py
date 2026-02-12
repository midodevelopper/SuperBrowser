"""
Profile Templates Service

Provides pre-configured, consistent profile templates for different platforms.
Templates are designed to pass fingerprint detection tests with realistic values.
"""

from typing import Any
from dataclasses import dataclass, field
from enum import Enum

import structlog

logger = structlog.get_logger(__name__)


class TemplateCategory(str, Enum):
    """Template categories."""

    WINDOWS = "windows"
    MACOS = "macos"
    LINUX = "linux"
    ANDROID = "android"
    IOS = "ios"


@dataclass
class ProfileTemplate:
    """A pre-configured profile template."""

    id: str
    name: str
    description: str
    category: TemplateCategory
    config: dict[str, Any]
    tags: list[str] = field(default_factory=list)
    recommended: bool = False


# ============================================================================
# Windows Templates
# ============================================================================

WINDOWS_11_CHROME_TEMPLATE = ProfileTemplate(
    id="win11-chrome-desktop",
    name="Windows 11 - Chrome Desktop",
    description="Standard Windows 11 desktop with Chrome browser. Most common configuration.",
    category=TemplateCategory.WINDOWS,
    tags=["desktop", "chrome", "common"],
    recommended=True,
    config={
        "_version": 2,
        "operating_system": "win11",
        "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        "locale": "en-US",
        "timezone_id": "America/New_York",
        "fill_timezone_based_on_ip": False,
        "viewport": {
            "width": 1920,
            "height": 1080,
            "devicePixelRatio": 1.0,
        },
        "navigator": {
            "platform": "Win32",
            "hardware_concurrency": 8,
            "device_memory": 16,
            "do_not_track": False,
            "languages": ["en-US", "en"],
            "fill_language_based_on_ip": False,
        },
        "geolocation": {
            "enabled": False,
            "behaviour": "prompt",
            "fill_based_on_ip": False,
        },
        "webrtc": {
            "enabled": True,
            "mode": "basic_alter",
        },
        "webgl": {
            "enabled": True,
            "vendor_override": True,
            "renderer_override": True,
            "vendor": "Google Inc. (NVIDIA)",
            "renderer": "ANGLE (NVIDIA, NVIDIA GeForce RTX 3080 Direct3D11 vs_5_0 ps_5_0, D3D11)",
            "unmasked_vendor": "NVIDIA Corporation",
            "unmasked_renderer": "NVIDIA GeForce RTX 3080/PCIe/SSE2",
            "shader_noise": True,
            "noise_intensity": 0.0001,
        },
        "canvas": {
            "enabled": True,
            "mode": "noise",
        },
        "audio": {
            "enabled": True,
            "mode": "noise",
        },
        "webgl_image": {
            "enabled": True,
            "mode": "noise",
        },
        "webgl_metadata": {
            "enabled": True,
            "mode": "noise",
        },
        "fonts": {
            "masking_enabled": True,
            "unicode_glyphs_protection": False,
            "font_count": 50,
        },
        "media": {
            "mask_devices": True,
            "microphones": 1,
            "cameras": 1,
            "speakers": 2,
        },
        "clientrects": {
            "enabled": True,
            "noise_level": 0.1,
        },
        "browser_features": {
            "allow_webcam_access": False,
            "active_session_lock": True,
            "show_profile_name": False,
        },
    },
)

WINDOWS_10_CHROME_TEMPLATE = ProfileTemplate(
    id="win10-chrome-desktop",
    name="Windows 10 - Chrome Desktop",
    description="Windows 10 desktop with Chrome. Still widely used configuration.",
    category=TemplateCategory.WINDOWS,
    tags=["desktop", "chrome"],
    config={
        "_version": 2,
        "operating_system": "win10",
        "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        "locale": "en-US",
        "timezone_id": "America/New_York",
        "viewport": {
            "width": 1920,
            "height": 1080,
            "devicePixelRatio": 1.0,
        },
        "navigator": {
            "platform": "Win32",
            "hardware_concurrency": 4,
            "device_memory": 8,
            "do_not_track": False,
            "languages": ["en-US", "en"],
        },
        "webrtc": {
            "enabled": True,
            "mode": "basic_alter",
        },
        "webgl": {
            "enabled": True,
            "vendor_override": True,
            "renderer_override": True,
            "vendor": "Google Inc. (Intel)",
            "renderer": "ANGLE (Intel, Intel(R) UHD Graphics 630 Direct3D11 vs_5_0 ps_5_0, D3D11)",
            "unmasked_vendor": "Intel Inc.",
            "unmasked_renderer": "Intel(R) UHD Graphics 630",
            "shader_noise": True,
            "noise_intensity": 0.0001,
        },
        "canvas": {"enabled": True, "mode": "noise"},
        "audio": {"enabled": True, "mode": "noise"},
        "webgl_image": {"enabled": True, "mode": "noise"},
        "webgl_metadata": {"enabled": True, "mode": "noise"},
        "fonts": {"masking_enabled": True, "font_count": 45},
        "media": {"mask_devices": True, "microphones": 1, "cameras": 1, "speakers": 1},
        "clientrects": {"enabled": True, "noise_level": 0.1},
    },
)

WINDOWS_GAMING_TEMPLATE = ProfileTemplate(
    id="win11-gaming",
    name="Windows 11 - Gaming PC",
    description="High-end Windows 11 gaming setup with powerful GPU.",
    category=TemplateCategory.WINDOWS,
    tags=["desktop", "gaming", "high-end"],
    config={
        "_version": 2,
        "operating_system": "win11",
        "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        "locale": "en-US",
        "viewport": {
            "width": 2560,
            "height": 1440,
            "devicePixelRatio": 1.0,
        },
        "navigator": {
            "platform": "Win32",
            "hardware_concurrency": 16,
            "device_memory": 32,
            "do_not_track": False,
            "languages": ["en-US", "en"],
        },
        "webgl": {
            "enabled": True,
            "vendor_override": True,
            "renderer_override": True,
            "vendor": "Google Inc. (NVIDIA)",
            "renderer": "ANGLE (NVIDIA, NVIDIA GeForce RTX 4090 Direct3D11 vs_5_0 ps_5_0, D3D11)",
            "unmasked_vendor": "NVIDIA Corporation",
            "unmasked_renderer": "NVIDIA GeForce RTX 4090/PCIe/SSE2",
            "shader_noise": True,
            "noise_intensity": 0.0001,
        },
        "webrtc": {"enabled": True, "mode": "basic_alter"},
        "canvas": {"enabled": True, "mode": "noise"},
        "audio": {"enabled": True, "mode": "noise"},
        "webgl_image": {"enabled": True, "mode": "noise"},
        "webgl_metadata": {"enabled": True, "mode": "noise"},
        "fonts": {"masking_enabled": True, "font_count": 60},
        "media": {"mask_devices": True, "microphones": 1, "cameras": 1, "speakers": 2},
        "clientrects": {"enabled": True, "noise_level": 0.1},
    },
)

# ============================================================================
# macOS Templates
# ============================================================================

MACOS_CHROME_TEMPLATE = ProfileTemplate(
    id="macos-chrome-desktop",
    name="macOS - Chrome Desktop",
    description="macOS Sonoma with Chrome browser on MacBook Pro.",
    category=TemplateCategory.MACOS,
    tags=["desktop", "chrome", "macbook"],
    recommended=True,
    config={
        "_version": 2,
        "operating_system": "macos14",
        "user_agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        "locale": "en-US",
        "timezone_id": "America/Los_Angeles",
        "viewport": {
            "width": 1512,
            "height": 982,
            "devicePixelRatio": 2.0,
        },
        "navigator": {
            "platform": "MacIntel",
            "hardware_concurrency": 10,
            "device_memory": 16,
            "do_not_track": False,
            "languages": ["en-US", "en"],
        },
        "webgl": {
            "enabled": True,
            "vendor_override": True,
            "renderer_override": True,
            "vendor": "Google Inc. (Apple)",
            "renderer": "ANGLE (Apple, Apple M2 Pro, OpenGL 4.1)",
            "unmasked_vendor": "Apple Inc.",
            "unmasked_renderer": "Apple M2 Pro",
            "shader_noise": True,
            "noise_intensity": 0.0001,
        },
        "webrtc": {"enabled": True, "mode": "basic_alter"},
        "canvas": {"enabled": True, "mode": "noise"},
        "audio": {"enabled": True, "mode": "noise"},
        "webgl_image": {"enabled": True, "mode": "noise"},
        "webgl_metadata": {"enabled": True, "mode": "noise"},
        "fonts": {"masking_enabled": True, "font_count": 40},
        "media": {"mask_devices": True, "microphones": 1, "cameras": 1, "speakers": 2},
        "clientrects": {"enabled": True, "noise_level": 0.1},
    },
)

MACOS_SAFARI_TEMPLATE = ProfileTemplate(
    id="macos-safari-desktop",
    name="macOS - Safari Desktop",
    description="macOS Sonoma with Safari browser. Native Apple experience.",
    category=TemplateCategory.MACOS,
    tags=["desktop", "safari", "native"],
    config={
        "_version": 2,
        "operating_system": "macos14",
        "user_agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Safari/605.1.15",
        "locale": "en-US",
        "timezone_id": "America/Los_Angeles",
        "viewport": {
            "width": 1440,
            "height": 900,
            "devicePixelRatio": 2.0,
        },
        "navigator": {
            "platform": "MacIntel",
            "hardware_concurrency": 8,
            "device_memory": 8,
            "do_not_track": False,
            "languages": ["en-US", "en"],
        },
        "webgl": {
            "enabled": True,
            "vendor_override": True,
            "renderer_override": True,
            "vendor": "Apple Inc.",
            "renderer": "Apple M1",
            "unmasked_vendor": "Apple Inc.",
            "unmasked_renderer": "Apple M1",
            "shader_noise": True,
            "noise_intensity": 0.0001,
        },
        "webrtc": {"enabled": True, "mode": "basic_alter"},
        "canvas": {"enabled": True, "mode": "noise"},
        "audio": {"enabled": True, "mode": "noise"},
        "fonts": {"masking_enabled": True, "font_count": 35},
        "media": {"mask_devices": True, "microphones": 1, "cameras": 1, "speakers": 2},
        "clientrects": {"enabled": True, "noise_level": 0.1},
    },
)

# ============================================================================
# Linux Templates
# ============================================================================

LINUX_CHROME_TEMPLATE = ProfileTemplate(
    id="linux-chrome-desktop",
    name="Linux - Chrome Desktop",
    description="Ubuntu Linux with Chrome browser. Common developer setup.",
    category=TemplateCategory.LINUX,
    tags=["desktop", "chrome", "developer"],
    config={
        "_version": 2,
        "operating_system": "linux",
        "user_agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        "locale": "en-US",
        "timezone_id": "Europe/London",
        "viewport": {
            "width": 1920,
            "height": 1080,
            "devicePixelRatio": 1.0,
        },
        "navigator": {
            "platform": "Linux x86_64",
            "hardware_concurrency": 8,
            "device_memory": 16,
            "do_not_track": False,
            "languages": ["en-US", "en"],
        },
        "webgl": {
            "enabled": True,
            "vendor_override": True,
            "renderer_override": True,
            "vendor": "Google Inc. (NVIDIA)",
            "renderer": "ANGLE (NVIDIA, NVIDIA GeForce GTX 1080/PCIe/SSE2, OpenGL 4.5)",
            "unmasked_vendor": "NVIDIA Corporation",
            "unmasked_renderer": "NVIDIA GeForce GTX 1080/PCIe/SSE2",
            "shader_noise": True,
            "noise_intensity": 0.0001,
        },
        "webrtc": {"enabled": True, "mode": "basic_alter"},
        "canvas": {"enabled": True, "mode": "noise"},
        "audio": {"enabled": True, "mode": "noise"},
        "webgl_image": {"enabled": True, "mode": "noise"},
        "webgl_metadata": {"enabled": True, "mode": "noise"},
        "fonts": {"masking_enabled": True, "font_count": 30},
        "media": {"mask_devices": True, "microphones": 1, "cameras": 0, "speakers": 1},
        "clientrects": {"enabled": True, "noise_level": 0.1},
    },
)

# ============================================================================
# Android Templates
# ============================================================================

ANDROID_CHROME_TEMPLATE = ProfileTemplate(
    id="android-chrome-mobile",
    name="Android - Chrome Mobile",
    description="Samsung Galaxy S23 with Chrome browser.",
    category=TemplateCategory.ANDROID,
    tags=["mobile", "chrome", "samsung"],
    recommended=True,
    config={
        "_version": 2,
        "operating_system": "android14",
        "user_agent": "Mozilla/5.0 (Linux; Android 14; SM-S918B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36",
        "locale": "en-US",
        "timezone_id": "America/New_York",
        "viewport": {
            "width": 412,
            "height": 915,
            "devicePixelRatio": 3.0,
        },
        "navigator": {
            "platform": "Linux armv81",
            "hardware_concurrency": 8,
            "device_memory": 8,
            "do_not_track": False,
            "languages": ["en-US", "en"],
        },
        "webgl": {
            "enabled": True,
            "vendor_override": True,
            "renderer_override": True,
            "vendor": "Qualcomm",
            "renderer": "Adreno (TM) 740",
            "unmasked_vendor": "Qualcomm",
            "unmasked_renderer": "Adreno (TM) 740",
            "shader_noise": True,
            "noise_intensity": 0.0001,
        },
        "webrtc": {"enabled": True, "mode": "basic_alter"},
        "canvas": {"enabled": True, "mode": "noise"},
        "audio": {"enabled": True, "mode": "noise"},
        "fonts": {"masking_enabled": True, "font_count": 20},
        "media": {"mask_devices": True, "microphones": 1, "cameras": 2, "speakers": 1},
        "clientrects": {"enabled": True, "noise_level": 0.1},
    },
)

ANDROID_PIXEL_TEMPLATE = ProfileTemplate(
    id="android-pixel",
    name="Android - Google Pixel",
    description="Google Pixel 8 Pro with Chrome browser.",
    category=TemplateCategory.ANDROID,
    tags=["mobile", "chrome", "pixel"],
    config={
        "_version": 2,
        "operating_system": "android14",
        "user_agent": "Mozilla/5.0 (Linux; Android 14; Pixel 8 Pro) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36",
        "locale": "en-US",
        "viewport": {
            "width": 412,
            "height": 892,
            "devicePixelRatio": 2.625,
        },
        "navigator": {
            "platform": "Linux armv81",
            "hardware_concurrency": 8,
            "device_memory": 12,
            "do_not_track": False,
            "languages": ["en-US", "en"],
        },
        "webgl": {
            "enabled": True,
            "vendor_override": True,
            "renderer_override": True,
            "vendor": "ARM",
            "renderer": "Mali-G715 Immortalis MC11",
            "unmasked_vendor": "ARM",
            "unmasked_renderer": "Mali-G715 Immortalis MC11",
            "shader_noise": True,
            "noise_intensity": 0.0001,
        },
        "webrtc": {"enabled": True, "mode": "basic_alter"},
        "canvas": {"enabled": True, "mode": "noise"},
        "audio": {"enabled": True, "mode": "noise"},
        "fonts": {"masking_enabled": True, "font_count": 20},
        "media": {"mask_devices": True, "microphones": 1, "cameras": 2, "speakers": 1},
        "clientrects": {"enabled": True, "noise_level": 0.1},
    },
)

# ============================================================================
# iOS Templates
# ============================================================================

IOS_SAFARI_TEMPLATE = ProfileTemplate(
    id="ios-safari-mobile",
    name="iOS - Safari Mobile",
    description="iPhone 15 Pro with Safari browser.",
    category=TemplateCategory.IOS,
    tags=["mobile", "safari", "iphone"],
    recommended=True,
    config={
        "_version": 2,
        "operating_system": "ios17",
        "user_agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 17_2 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Mobile/15E148 Safari/604.1",
        "locale": "en-US",
        "timezone_id": "America/Los_Angeles",
        "viewport": {
            "width": 393,
            "height": 852,
            "devicePixelRatio": 3.0,
        },
        "navigator": {
            "platform": "iPhone",
            "hardware_concurrency": 6,
            "device_memory": 8,
            "do_not_track": False,
            "languages": ["en-US", "en"],
        },
        "webgl": {
            "enabled": True,
            "vendor_override": True,
            "renderer_override": True,
            "vendor": "Apple Inc.",
            "renderer": "Apple GPU",
            "unmasked_vendor": "Apple Inc.",
            "unmasked_renderer": "Apple GPU",
            "shader_noise": True,
            "noise_intensity": 0.0001,
        },
        "webrtc": {"enabled": True, "mode": "basic_alter"},
        "canvas": {"enabled": True, "mode": "noise"},
        "audio": {"enabled": True, "mode": "noise"},
        "fonts": {"masking_enabled": True, "font_count": 15},
        "media": {"mask_devices": True, "microphones": 1, "cameras": 2, "speakers": 1},
        "clientrects": {"enabled": True, "noise_level": 0.1},
    },
)

IOS_IPAD_TEMPLATE = ProfileTemplate(
    id="ios-ipad",
    name="iOS - iPad Pro",
    description="iPad Pro 12.9\" with Safari browser.",
    category=TemplateCategory.IOS,
    tags=["tablet", "safari", "ipad"],
    config={
        "_version": 2,
        "operating_system": "ios17",
        "user_agent": "Mozilla/5.0 (iPad; CPU OS 17_2 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Mobile/15E148 Safari/604.1",
        "locale": "en-US",
        "viewport": {
            "width": 1024,
            "height": 1366,
            "devicePixelRatio": 2.0,
        },
        "navigator": {
            "platform": "iPad",
            "hardware_concurrency": 8,
            "device_memory": 16,
            "do_not_track": False,
            "languages": ["en-US", "en"],
        },
        "webgl": {
            "enabled": True,
            "vendor_override": True,
            "renderer_override": True,
            "vendor": "Apple Inc.",
            "renderer": "Apple GPU",
            "unmasked_vendor": "Apple Inc.",
            "unmasked_renderer": "Apple GPU",
            "shader_noise": True,
            "noise_intensity": 0.0001,
        },
        "webrtc": {"enabled": True, "mode": "basic_alter"},
        "canvas": {"enabled": True, "mode": "noise"},
        "audio": {"enabled": True, "mode": "noise"},
        "fonts": {"masking_enabled": True, "font_count": 15},
        "media": {"mask_devices": True, "microphones": 1, "cameras": 2, "speakers": 2},
        "clientrects": {"enabled": True, "noise_level": 0.1},
    },
)

# ============================================================================
# Template Registry
# ============================================================================

ALL_TEMPLATES: list[ProfileTemplate] = [
    # Windows
    WINDOWS_11_CHROME_TEMPLATE,
    WINDOWS_10_CHROME_TEMPLATE,
    WINDOWS_GAMING_TEMPLATE,
    # macOS
    MACOS_CHROME_TEMPLATE,
    MACOS_SAFARI_TEMPLATE,
    # Linux
    LINUX_CHROME_TEMPLATE,
    # Android
    ANDROID_CHROME_TEMPLATE,
    ANDROID_PIXEL_TEMPLATE,
    # iOS
    IOS_SAFARI_TEMPLATE,
    IOS_IPAD_TEMPLATE,
]

TEMPLATE_BY_ID: dict[str, ProfileTemplate] = {t.id: t for t in ALL_TEMPLATES}


class ProfileTemplateService:
    """Service for managing profile templates."""

    @staticmethod
    def get_all_templates() -> list[ProfileTemplate]:
        """Get all available templates."""
        return ALL_TEMPLATES

    @staticmethod
    def get_template_by_id(template_id: str) -> ProfileTemplate | None:
        """Get a template by its ID."""
        return TEMPLATE_BY_ID.get(template_id)

    @staticmethod
    def get_templates_by_category(category: TemplateCategory) -> list[ProfileTemplate]:
        """Get all templates in a category."""
        return [t for t in ALL_TEMPLATES if t.category == category]

    @staticmethod
    def get_recommended_templates() -> list[ProfileTemplate]:
        """Get recommended templates."""
        return [t for t in ALL_TEMPLATES if t.recommended]

    @staticmethod
    def search_templates(
        query: str | None = None,
        category: TemplateCategory | None = None,
        tags: list[str] | None = None,
    ) -> list[ProfileTemplate]:
        """
        Search templates.

        Args:
            query: Text to search in name/description
            category: Filter by category
            tags: Filter by tags (matches if any tag matches)

        Returns:
            list: Matching templates
        """
        results = ALL_TEMPLATES

        if category:
            results = [t for t in results if t.category == category]

        if tags:
            results = [t for t in results if any(tag in t.tags for tag in tags)]

        if query:
            query_lower = query.lower()
            results = [
                t for t in results
                if query_lower in t.name.lower() or query_lower in t.description.lower()
            ]

        return results

    @staticmethod
    def get_template_config(template_id: str) -> dict[str, Any] | None:
        """Get the config for a template."""
        template = TEMPLATE_BY_ID.get(template_id)
        if template:
            return template.config.copy()
        return None
