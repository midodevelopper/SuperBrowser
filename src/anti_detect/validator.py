"""
Configuration Validator

Validates anti-detection configurations for consistency and potential issues.
M3 milestone implementation.
"""

from dataclasses import dataclass, field
from typing import Any


@dataclass
class ValidationResult:
    """Result of configuration validation."""

    valid: bool
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def validate_canvas_config(config: dict[str, Any]) -> tuple[list[str], list[str]]:
    """Validate canvas configuration."""
    errors = []
    warnings = []

    if not config.get("enabled"):
        return errors, warnings

    noise_level = config.get("noise_level", "medium")
    if noise_level not in ("low", "medium", "high"):
        errors.append(f"Invalid canvas noise_level: {noise_level}. Must be 'low', 'medium', or 'high'.")

    if noise_level == "high":
        warnings.append("Canvas noise_level 'high' may cause visible artifacts on some sites.")

    return errors, warnings


def validate_webgl_config(config: dict[str, Any]) -> tuple[list[str], list[str]]:
    """Validate WebGL configuration."""
    errors = []
    warnings = []

    if not config.get("enabled"):
        return errors, warnings

    # Check vendor/renderer consistency
    if config.get("vendor_override") and not config.get("vendor"):
        warnings.append("WebGL vendor_override enabled but no vendor specified. Using default.")

    if config.get("renderer_override") and not config.get("renderer"):
        warnings.append("WebGL renderer_override enabled but no renderer specified. Using default.")

    # Check noise intensity
    noise = config.get("noise_intensity", 0.0001)
    if not isinstance(noise, (int, float)) or noise < 0:
        errors.append(f"Invalid WebGL noise_intensity: {noise}. Must be a positive number.")
    elif noise > 0.01:
        warnings.append("WebGL noise_intensity > 0.01 may cause visible rendering issues.")

    # Check vendor/renderer consistency
    vendor = config.get("unmasked_vendor", "")
    renderer = config.get("unmasked_renderer", "")
    if vendor and renderer:
        # NVIDIA vendor should have NVIDIA renderer
        if "nvidia" in vendor.lower() and "nvidia" not in renderer.lower():
            warnings.append("WebGL vendor/renderer mismatch: NVIDIA vendor with non-NVIDIA renderer.")
        # Intel vendor should have Intel renderer
        if "intel" in vendor.lower() and "intel" not in renderer.lower():
            warnings.append("WebGL vendor/renderer mismatch: Intel vendor with non-Intel renderer.")
        # AMD vendor should have AMD/Radeon renderer
        if "amd" in vendor.lower() and not any(x in renderer.lower() for x in ["amd", "radeon"]):
            warnings.append("WebGL vendor/renderer mismatch: AMD vendor with non-AMD renderer.")

    return errors, warnings


def validate_audio_config(config: dict[str, Any]) -> tuple[list[str], list[str]]:
    """Validate audio configuration."""
    errors = []
    warnings = []

    if not config.get("enabled"):
        return errors, warnings

    noise = config.get("noise_intensity", 0.0001)
    if not isinstance(noise, (int, float)) or noise < 0:
        errors.append(f"Invalid audio noise_intensity: {noise}. Must be a positive number.")
    elif noise > 0.01:
        warnings.append("Audio noise_intensity > 0.01 may cause audible artifacts.")

    return errors, warnings


def validate_navigator_config(config: dict[str, Any]) -> tuple[list[str], list[str]]:
    """Validate navigator configuration."""
    errors = []
    warnings = []

    if not config.get("enabled"):
        return errors, warnings

    # Check platform
    if config.get("platform_override"):
        platform = config.get("platform", "")
        valid_platforms = ["Win32", "Win64", "MacIntel", "Linux x86_64", "Linux armv7l"]
        if platform and platform not in valid_platforms:
            warnings.append(f"Navigator platform '{platform}' is not a common value.")

    # Check hardware concurrency
    if config.get("hardware_concurrency_override"):
        cores = config.get("hardware_concurrency", 8)
        if not isinstance(cores, int) or cores < 1:
            errors.append(f"Invalid hardware_concurrency: {cores}. Must be a positive integer.")
        elif cores > 64:
            warnings.append("hardware_concurrency > 64 is unusual and may be a fingerprint indicator.")

    # Check device memory
    if config.get("device_memory_override"):
        memory = config.get("device_memory", 8)
        valid_memory = [0.25, 0.5, 1, 2, 4, 8, 16, 32, 64]
        if memory not in valid_memory:
            warnings.append(f"device_memory {memory} is not a standard value. Valid: {valid_memory}")

    # Check language consistency
    if config.get("language_override"):
        lang = config.get("language", "")
        langs = config.get("languages", [])
        if lang and langs and lang not in langs:
            errors.append(f"Navigator language '{lang}' not in languages list {langs}.")
        if langs and len(langs) > 10:
            warnings.append("Navigator languages list is unusually long.")

    return errors, warnings


def validate_clientrects_config(config: dict[str, Any]) -> tuple[list[str], list[str]]:
    """Validate clientrects configuration."""
    errors = []
    warnings = []

    if not config.get("enabled"):
        return errors, warnings

    noise = config.get("noise_level", 0.1)
    if not isinstance(noise, (int, float)) or noise < 0:
        errors.append(f"Invalid clientrects noise_level: {noise}. Must be a positive number.")
    elif noise > 1:
        warnings.append("ClientRects noise_level > 1 may cause layout issues on some sites.")

    return errors, warnings


def validate_fonts_config(config: dict[str, Any]) -> tuple[list[str], list[str]]:
    """Validate fonts configuration."""
    errors = []
    warnings = []

    if not config.get("enabled"):
        return errors, warnings

    allowed = config.get("allowed_fonts", [])
    if not isinstance(allowed, list):
        errors.append("fonts allowed_fonts must be a list.")
    elif len(allowed) == 0:
        warnings.append("Empty allowed_fonts list will make font detection very suspicious.")
    elif len(allowed) < 5:
        warnings.append("Very few allowed fonts may be a fingerprint indicator.")

    return errors, warnings


def validate_media_config(config: dict[str, Any]) -> tuple[list[str], list[str]]:
    """Validate media configuration."""
    errors = []
    warnings = []

    if not config.get("enabled"):
        return errors, warnings

    mics = config.get("microphones", 1)
    cams = config.get("cameras", 1)
    speakers = config.get("speakers", 1)

    for name, val in [("microphones", mics), ("cameras", cams), ("speakers", speakers)]:
        if not isinstance(val, int) or val < 0:
            errors.append(f"Invalid media {name}: {val}. Must be a non-negative integer.")
        elif val > 5:
            warnings.append(f"media {name} > 5 is unusual.")

    # No speakers is suspicious
    if speakers == 0:
        warnings.append("Zero speakers is unusual and may be a fingerprint indicator.")

    return errors, warnings


def validate_webrtc_config(config: dict[str, Any]) -> tuple[list[str], list[str]]:
    """Validate WebRTC configuration."""
    errors = []
    warnings = []

    if not config.get("enabled"):
        return errors, warnings

    mode = config.get("mode", "basic_alter")
    valid_modes = ["disabled", "basic_alter", "sdp_munge", "real"]
    if mode not in valid_modes:
        errors.append(f"Invalid WebRTC mode: {mode}. Must be one of {valid_modes}.")

    if mode == "disabled":
        warnings.append("WebRTC disabled mode will break video calling and some games.")

    if mode == "sdp_munge" and config.get("remove_candidates"):
        warnings.append("WebRTC remove_candidates with sdp_munge may break P2P connections.")

    return errors, warnings


def validate_techniques(techniques: dict[str, Any]) -> ValidationResult:
    """
    Validate all techniques in a configuration.

    Args:
        techniques: Dict of technique configurations

    Returns:
        ValidationResult with errors and warnings
    """
    all_errors = []
    all_warnings = []

    validators = [
        ("canvas", validate_canvas_config),
        ("webgl", validate_webgl_config),
        ("audio", validate_audio_config),
        ("navigator", validate_navigator_config),
        ("clientrects", validate_clientrects_config),
        ("fonts", validate_fonts_config),
        ("media", validate_media_config),
        ("webrtc", validate_webrtc_config),
    ]

    for name, validator in validators:
        config = techniques.get(name, {})
        errors, warnings = validator(config)
        all_errors.extend(errors)
        all_warnings.extend(warnings)

    # Cross-technique validation
    nav_enabled = techniques.get("navigator", {}).get("enabled", False)
    webgl_enabled = techniques.get("webgl", {}).get("enabled", False)

    if nav_enabled and webgl_enabled:
        # Check platform/renderer consistency
        platform = techniques.get("navigator", {}).get("platform", "")
        renderer = techniques.get("webgl", {}).get("unmasked_renderer", "")
        if platform and renderer:
            if "win" in platform.lower() and "metal" in renderer.lower():
                all_warnings.append("Inconsistent: Windows platform with Metal (macOS) renderer.")
            if "mac" in platform.lower() and "direct3d" in renderer.lower():
                all_warnings.append("Inconsistent: macOS platform with Direct3D (Windows) renderer.")

    return ValidationResult(
        valid=len(all_errors) == 0,
        errors=all_errors,
        warnings=all_warnings,
    )


def validate_policy_config(config: dict[str, Any]) -> ValidationResult:
    """
    Validate a complete policy configuration.

    Args:
        config: Full policy config dict

    Returns:
        ValidationResult with errors and warnings
    """
    errors = []
    warnings = []

    # Check required fields
    if "techniques" not in config:
        errors.append("Missing 'techniques' field in configuration.")
        return ValidationResult(valid=False, errors=errors, warnings=warnings)

    # Check aggressiveness
    aggressiveness = config.get("aggressiveness", "balanced")
    valid_levels = ["qa", "balanced", "aggressive"]
    if aggressiveness not in valid_levels:
        warnings.append(f"Unknown aggressiveness level: {aggressiveness}. Using 'balanced'.")

    # Validate techniques
    techniques_result = validate_techniques(config["techniques"])
    errors.extend(techniques_result.errors)
    warnings.extend(techniques_result.warnings)

    return ValidationResult(
        valid=len(errors) == 0,
        errors=errors,
        warnings=warnings,
    )
