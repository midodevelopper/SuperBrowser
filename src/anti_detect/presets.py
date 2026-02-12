"""
Anti-Detection Presets

Predefined configurations for different aggressiveness levels.
M3 milestone implementation.
"""

from typing import Any


# QA Preset - Minimal changes, mainly for testing
QA_PRESET: dict[str, Any] = {
    "name": "QA",
    "description": "Minimal anti-detection for QA testing. Low impact on fingerprint.",
    "aggressiveness": "qa",
    "techniques": {
        # Canvas
        "canvas": {
            "enabled": True,
            "noise_level": "low",  # off, low, medium, high
        },
        # WebGL
        "webgl": {
            "enabled": True,
            "vendor_override": False,
            "renderer_override": False,
            "shader_noise": False,
            "noise_intensity": 0.00001,
        },
        # Audio
        "audio": {
            "enabled": True,
            "noise_intensity": 0.00001,
        },
        # Navigator
        "navigator": {
            "enabled": True,
            "hide_webdriver": True,
            "platform_override": False,
            "hardware_concurrency_override": False,
            "device_memory_override": False,
            "language_override": False,
            "do_not_track": False,
        },
        # ClientRects
        "clientrects": {
            "enabled": False,  # Disabled for QA
            "noise_level": 0.05,
        },
        # Fonts
        "fonts": {
            "enabled": False,  # Disabled for QA
            "allowed_fonts": [],
        },
        # Media devices
        "media": {
            "enabled": False,  # Disabled for QA
            "microphones": 1,
            "cameras": 1,
            "speakers": 1,
        },
        # WebRTC
        "webrtc": {
            "enabled": True,
            "mode": "real",  # disabled, basic_alter, sdp_munge, real
            "public_ip": None,
            "local_ip": None,
        },
        # Geolocation
        "geolocation": {
            "enabled": False,
            "latitude": None,
            "longitude": None,
            "accuracy": 100,
        },
    },
}


# Balanced Preset - Good balance between detection avoidance and stability
BALANCED_PRESET: dict[str, Any] = {
    "name": "Balanced",
    "description": "Balanced anti-detection for general use. Moderate fingerprint changes.",
    "aggressiveness": "balanced",
    "techniques": {
        # Canvas
        "canvas": {
            "enabled": True,
            "noise_level": "medium",
        },
        # WebGL
        "webgl": {
            "enabled": True,
            "vendor_override": True,
            "renderer_override": True,
            "shader_noise": True,
            "noise_intensity": 0.0001,
            # Default overrides for balanced mode
            "vendor": "Google Inc. (NVIDIA)",
            "renderer": "ANGLE (NVIDIA, NVIDIA GeForce GTX 1080 Direct3D11 vs_5_0 ps_5_0, D3D11)",
            "unmasked_vendor": "NVIDIA Corporation",
            "unmasked_renderer": "NVIDIA GeForce GTX 1080/PCIe/SSE2",
        },
        # Audio
        "audio": {
            "enabled": True,
            "noise_intensity": 0.0001,
        },
        # Navigator
        "navigator": {
            "enabled": True,
            "hide_webdriver": True,
            "platform_override": True,
            "platform": "Win32",
            "hardware_concurrency_override": True,
            "hardware_concurrency": 8,
            "device_memory_override": True,
            "device_memory": 8,
            "language_override": True,
            "language": "en-US",
            "languages": ["en-US", "en"],
            "do_not_track": False,
        },
        # ClientRects
        "clientrects": {
            "enabled": True,
            "noise_level": 0.1,
        },
        # Fonts
        "fonts": {
            "enabled": True,
            "allowed_fonts": [
                "Arial",
                "Arial Black",
                "Comic Sans MS",
                "Courier New",
                "Georgia",
                "Impact",
                "Times New Roman",
                "Trebuchet MS",
                "Verdana",
                "Helvetica",
                "Tahoma",
            ],
        },
        # Media devices
        "media": {
            "enabled": True,
            "microphones": 1,
            "cameras": 1,
            "speakers": 1,
        },
        # WebRTC
        "webrtc": {
            "enabled": True,
            "mode": "basic_alter",
            "public_ip": None,
            "local_ip": None,
        },
        # Geolocation
        "geolocation": {
            "enabled": False,
            "latitude": None,
            "longitude": None,
            "accuracy": 100,
        },
    },
    "advanced": {
        # Media Codecs - control video/audio codec fingerprint
        "media_codecs": {
            "enabled": True,
            "h264": True,
            "h265": False,  # Not widely supported on Windows
            "vp8": True,
            "vp9": True,
            "av1": True,
            "theora": False,
            "aac": True,
            "opus": True,
            "vorbis": True,
            "mp3": True,
            "flac": True,
            "ac3": False,
            "eac3": False,
        },
    },
}


# Aggressive Preset - Maximum anti-detection, may break some sites
AGGRESSIVE_PRESET: dict[str, Any] = {
    "name": "Aggressive",
    "description": "Maximum anti-detection. May cause compatibility issues with some sites.",
    "aggressiveness": "aggressive",
    "techniques": {
        # Canvas
        "canvas": {
            "enabled": True,
            "noise_level": "high",
        },
        # WebGL
        "webgl": {
            "enabled": True,
            "vendor_override": True,
            "renderer_override": True,
            "shader_noise": True,
            "noise_intensity": 0.001,
            "vendor": "Google Inc. (Intel)",
            "renderer": "ANGLE (Intel, Intel(R) UHD Graphics 630 Direct3D11 vs_5_0 ps_5_0, D3D11)",
            "unmasked_vendor": "Intel Inc.",
            "unmasked_renderer": "Intel(R) UHD Graphics 630",
        },
        # Audio
        "audio": {
            "enabled": True,
            "noise_intensity": 0.001,
        },
        # Navigator
        "navigator": {
            "enabled": True,
            "hide_webdriver": True,
            "platform_override": True,
            "platform": "Win32",
            "hardware_concurrency_override": True,
            "hardware_concurrency": 4,
            "device_memory_override": True,
            "device_memory": 4,
            "language_override": True,
            "language": "en-US",
            "languages": ["en-US"],
            "max_touch_points": 0,
            "fake_battery": True,
            "hide_permissions": True,
            "do_not_track": False,
        },
        # ClientRects
        "clientrects": {
            "enabled": True,
            "noise_level": 0.2,
        },
        # Fonts
        "fonts": {
            "enabled": True,
            "allowed_fonts": [
                "Arial",
                "Courier New",
                "Georgia",
                "Times New Roman",
                "Verdana",
            ],
        },
        # Media devices
        "media": {
            "enabled": True,
            "microphones": 0,
            "cameras": 0,
            "speakers": 1,
        },
        # WebRTC
        "webrtc": {
            "enabled": True,
            "mode": "sdp_munge",
            "remove_candidates": False,
            "no_stun": True,
            "public_ip": None,
            "local_ip": None,
        },
        # Geolocation
        "geolocation": {
            "enabled": False,
            "latitude": None,
            "longitude": None,
            "accuracy": 100,
        },
    },
    "advanced": {
        # Media Codecs - more restrictive to reduce fingerprint surface
        "media_codecs": {
            "enabled": True,
            "h264": True,
            "h265": False,
            "vp8": True,
            "vp9": True,
            "av1": False,  # Disabled for simpler fingerprint
            "theora": False,
            "aac": True,
            "opus": True,
            "vorbis": False,  # Disabled for simpler fingerprint
            "mp3": True,
            "flac": False,  # Disabled for simpler fingerprint
            "ac3": False,
            "eac3": False,
        },
    },
}


# All presets indexed by name
PRESETS: dict[str, dict[str, Any]] = {
    "qa": QA_PRESET,
    "balanced": BALANCED_PRESET,
    "aggressive": AGGRESSIVE_PRESET,
}


def get_preset(name: str) -> dict[str, Any] | None:
    """
    Get a preset by name.

    Args:
        name: Preset name ('qa', 'balanced', 'aggressive')

    Returns:
        Preset configuration dict or None if not found
    """
    return PRESETS.get(name.lower())


def get_preset_names() -> list[str]:
    """Get list of available preset names."""
    return list(PRESETS.keys())


def merge_with_preset(
    preset_name: str,
    overrides: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Get a preset and merge with custom overrides.

    Args:
        preset_name: Base preset name
        overrides: Optional overrides to apply

    Returns:
        Merged configuration
    """
    preset = get_preset(preset_name)
    if not preset:
        preset = BALANCED_PRESET.copy()

    if not overrides:
        return preset

    # Deep merge overrides into preset
    result = preset.copy()
    techniques = result.get("techniques", {}).copy()

    for key, value in overrides.items():
        if key == "techniques" and isinstance(value, dict):
            for tech_key, tech_value in value.items():
                if tech_key in techniques and isinstance(techniques[tech_key], dict):
                    techniques[tech_key] = {**techniques[tech_key], **tech_value}
                else:
                    techniques[tech_key] = tech_value
        else:
            result[key] = value

    result["techniques"] = techniques
    return result
