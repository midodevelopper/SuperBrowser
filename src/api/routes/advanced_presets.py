"""
Advanced Anti-Detection Presets API

Provides endpoints for managing advanced anti-detection feature presets:
- TLS fingerprint presets
- Client Hints presets
- WebGPU presets
- Speech voices presets
- Media codecs presets

Implementation: M4 milestone
"""

from typing import Any

import structlog
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from src.db.repository import get_connection

router = APIRouter()
logger = structlog.get_logger(__name__)


# ============================================================================
# Schemas
# ============================================================================


class TLSFingerprintPreset(BaseModel):
    """TLS fingerprint preset schema (matches tls_fingerprint_presets table)."""
    id: str
    name: str
    description: str | None = None
    browser_type: str
    browser_version: str | None = None
    os_type: str
    ja3_string: str | None = None
    ja4_string: str | None = None
    http2_fingerprint: str | None = None
    cipher_suites: list[str] | None = None
    extensions: list[str] | None = None
    is_default: bool | None = None


class ClientHintsPreset(BaseModel):
    """Client Hints preset schema (matches client_hints_presets table)."""
    id: str
    name: str
    description: str | None = None
    browser_type: str
    browser_version: str
    os_type: str
    sec_ch_ua: str
    sec_ch_ua_mobile: bool
    sec_ch_ua_platform: str
    sec_ch_ua_platform_version: str | None = None
    sec_ch_ua_arch: str | None = None
    sec_ch_ua_bitness: str | None = None
    sec_ch_ua_model: str | None = None
    sec_ch_ua_full_version_list: str | None = None
    is_default: bool | None = None


class WebGPUPreset(BaseModel):
    """WebGPU preset schema (matches webgpu_presets table)."""
    id: str
    name: str
    description: str | None = None
    vendor_id: str
    device_id: str
    vendor: str
    architecture: str | None = None
    gpu_description: str | None = None
    features: list[str] | None = None
    limits: dict[str, Any] | None = None
    is_default: bool | None = None


class SpeechVoicesPreset(BaseModel):
    """Speech voices preset schema (matches speech_voices_presets table)."""
    id: str
    name: str
    os_type: str
    locale: str
    voices: list[dict[str, Any]]
    is_default: bool | None = None


class MediaCodecsPreset(BaseModel):
    """Media codecs preset schema (matches media_codecs_presets table)."""
    id: str
    name: str
    browser_type: str
    os_type: str
    video_codecs: list[str]
    audio_codecs: list[str]
    h265_supported: bool | None = None
    av1_supported: bool | None = None
    is_default: bool | None = None


class AdvancedPresetsResponse(BaseModel):
    """Combined response with all preset types."""
    tls_fingerprints: list[TLSFingerprintPreset]
    client_hints: list[ClientHintsPreset]
    webgpu: list[WebGPUPreset]
    speech_voices: list[SpeechVoicesPreset]
    media_codecs: list[MediaCodecsPreset]


class AdvancedFeaturesConfig(BaseModel):
    """Full advanced features configuration schema."""
    automation: dict[str, Any] | None = None
    client_hints: dict[str, Any] | None = None
    webgpu: dict[str, Any] | None = None
    tls_fingerprint: dict[str, Any] | None = None
    port_scan_protection: dict[str, Any] | None = None
    battery: dict[str, Any] | None = None
    network_info: dict[str, Any] | None = None
    sensors: dict[str, Any] | None = None
    preferences: dict[str, Any] | None = None
    permissions: dict[str, Any] | None = None
    speech_synthesis: dict[str, Any] | None = None
    drm: dict[str, Any] | None = None
    privacy_mode: dict[str, Any] | None = None
    display: dict[str, Any] | None = None
    hardware_noise: dict[str, Any] | None = None
    media_codecs: dict[str, Any] | None = None
    keyboard_layout: dict[str, Any] | None = None
    dns: dict[str, Any] | None = None
    cookie_robot: dict[str, Any] | None = None


# ============================================================================
# Endpoints
# ============================================================================


import json


def parse_json(val: str | None) -> Any:
    """Parse JSON string, returning None if invalid."""
    if val is None:
        return None
    try:
        return json.loads(val)
    except (json.JSONDecodeError, TypeError):
        return val


async def _fetch_all(query: str) -> list[dict[str, Any]]:
    """Execute query and fetch all rows as dicts."""
    conn = await get_connection()
    cursor = await conn.execute(query)
    rows = await cursor.fetchall()
    # Convert aiosqlite.Row objects to dicts
    return [dict(row) for row in rows]


@router.get("/advanced-presets", response_model=AdvancedPresetsResponse)
async def list_all_presets() -> AdvancedPresetsResponse:
    """
    Get all advanced anti-detection presets.

    Returns all preset types for TLS, Client Hints, WebGPU, Speech, and Media.
    """
    # Fetch all preset types
    tls_rows = await _fetch_all("SELECT * FROM tls_fingerprint_presets ORDER BY name")
    client_hints_rows = await _fetch_all("SELECT * FROM client_hints_presets ORDER BY name")
    webgpu_rows = await _fetch_all("SELECT * FROM webgpu_presets ORDER BY name")
    speech_rows = await _fetch_all("SELECT * FROM speech_voices_presets ORDER BY name")
    media_rows = await _fetch_all("SELECT * FROM media_codecs_presets ORDER BY name")

    tls_presets = [
        TLSFingerprintPreset(
            id=row["id"],
            name=row["name"],
            description=row.get("description"),
            browser_type=row.get("browser_type"),
            browser_version=row.get("browser_version"),
            os_type=row.get("os_type"),
            ja3_string=row.get("ja3_string"),
            ja4_string=row.get("ja4_string"),
            http2_fingerprint=row.get("http2_fingerprint"),
            cipher_suites=parse_json(row.get("cipher_suites")),
            extensions=parse_json(row.get("extensions")),
            is_default=bool(row.get("is_default")),
        )
        for row in tls_rows
    ]

    client_hints_presets = [
        ClientHintsPreset(
            id=row["id"],
            name=row["name"],
            description=row.get("description"),
            browser_type=row.get("browser_type"),
            browser_version=row.get("browser_version"),
            os_type=row.get("os_type"),
            sec_ch_ua=row.get("sec_ch_ua"),
            sec_ch_ua_mobile=bool(row.get("sec_ch_ua_mobile")),
            sec_ch_ua_platform=row.get("sec_ch_ua_platform"),
            sec_ch_ua_platform_version=row.get("sec_ch_ua_platform_version"),
            sec_ch_ua_arch=row.get("sec_ch_ua_arch"),
            sec_ch_ua_bitness=row.get("sec_ch_ua_bitness"),
            sec_ch_ua_model=row.get("sec_ch_ua_model"),
            sec_ch_ua_full_version_list=row.get("sec_ch_ua_full_version_list"),
            is_default=bool(row.get("is_default")),
        )
        for row in client_hints_rows
    ]

    webgpu_presets = [
        WebGPUPreset(
            id=row["id"],
            name=row["name"],
            description=row.get("description"),
            vendor_id=row.get("vendor_id"),
            device_id=row.get("device_id"),
            vendor=row.get("vendor"),
            architecture=row.get("architecture"),
            gpu_description=row.get("gpu_description"),
            features=parse_json(row.get("features")),
            limits=parse_json(row.get("limits")),
            is_default=bool(row.get("is_default")),
        )
        for row in webgpu_rows
    ]

    speech_presets = [
        SpeechVoicesPreset(
            id=row["id"],
            name=row["name"],
            os_type=row.get("os_type"),
            locale=row.get("locale"),
            voices=parse_json(row.get("voices")) or [],
            is_default=bool(row.get("is_default")),
        )
        for row in speech_rows
    ]

    media_presets = [
        MediaCodecsPreset(
            id=row["id"],
            name=row["name"],
            browser_type=row.get("browser_type"),
            os_type=row.get("os_type"),
            video_codecs=parse_json(row.get("video_codecs")) or [],
            audio_codecs=parse_json(row.get("audio_codecs")) or [],
            h265_supported=bool(row.get("h265_supported")) if row.get("h265_supported") is not None else None,
            av1_supported=bool(row.get("av1_supported")) if row.get("av1_supported") is not None else None,
            is_default=bool(row.get("is_default")),
        )
        for row in media_rows
    ]

    return AdvancedPresetsResponse(
        tls_fingerprints=tls_presets,
        client_hints=client_hints_presets,
        webgpu=webgpu_presets,
        speech_voices=speech_presets,
        media_codecs=media_presets,
    )


@router.get("/advanced-presets/tls", response_model=list[TLSFingerprintPreset])
async def list_tls_presets() -> list[TLSFingerprintPreset]:
    """Get all TLS fingerprint presets."""
    rows = await _fetch_all("SELECT * FROM tls_fingerprint_presets ORDER BY name")

    return [
        TLSFingerprintPreset(
            id=row["id"],
            name=row["name"],
            description=row.get("description"),
            browser_type=row.get("browser_type"),
            browser_version=row.get("browser_version"),
            os_type=row.get("os_type"),
            ja3_string=row.get("ja3_string"),
            ja4_string=row.get("ja4_string"),
            http2_fingerprint=row.get("http2_fingerprint"),
            cipher_suites=parse_json(row.get("cipher_suites")),
            extensions=parse_json(row.get("extensions")),
            is_default=bool(row.get("is_default")),
        )
        for row in rows
    ]


@router.get("/advanced-presets/client-hints", response_model=list[ClientHintsPreset])
async def list_client_hints_presets() -> list[ClientHintsPreset]:
    """Get all Client Hints presets."""
    rows = await _fetch_all("SELECT * FROM client_hints_presets ORDER BY name")

    return [
        ClientHintsPreset(
            id=row["id"],
            name=row["name"],
            description=row.get("description"),
            browser_type=row.get("browser_type"),
            browser_version=row.get("browser_version"),
            os_type=row.get("os_type"),
            sec_ch_ua=row.get("sec_ch_ua"),
            sec_ch_ua_mobile=bool(row.get("sec_ch_ua_mobile")),
            sec_ch_ua_platform=row.get("sec_ch_ua_platform"),
            sec_ch_ua_platform_version=row.get("sec_ch_ua_platform_version"),
            sec_ch_ua_arch=row.get("sec_ch_ua_arch"),
            sec_ch_ua_bitness=row.get("sec_ch_ua_bitness"),
            sec_ch_ua_model=row.get("sec_ch_ua_model"),
            sec_ch_ua_full_version_list=row.get("sec_ch_ua_full_version_list"),
            is_default=bool(row.get("is_default")),
        )
        for row in rows
    ]


@router.get("/advanced-presets/webgpu", response_model=list[WebGPUPreset])
async def list_webgpu_presets() -> list[WebGPUPreset]:
    """Get all WebGPU presets."""
    rows = await _fetch_all("SELECT * FROM webgpu_presets ORDER BY name")

    return [
        WebGPUPreset(
            id=row["id"],
            name=row["name"],
            description=row.get("description"),
            vendor_id=row.get("vendor_id"),
            device_id=row.get("device_id"),
            vendor=row.get("vendor"),
            architecture=row.get("architecture"),
            gpu_description=row.get("gpu_description"),
            features=parse_json(row.get("features")),
            limits=parse_json(row.get("limits")),
            is_default=bool(row.get("is_default")),
        )
        for row in rows
    ]


@router.get("/advanced-presets/speech", response_model=list[SpeechVoicesPreset])
async def list_speech_presets() -> list[SpeechVoicesPreset]:
    """Get all Speech voices presets."""
    rows = await _fetch_all("SELECT * FROM speech_voices_presets ORDER BY name")

    return [
        SpeechVoicesPreset(
            id=row["id"],
            name=row["name"],
            os_type=row.get("os_type"),
            locale=row.get("locale"),
            voices=parse_json(row.get("voices")) or [],
            is_default=bool(row.get("is_default")),
        )
        for row in rows
    ]


@router.get("/advanced-presets/media", response_model=list[MediaCodecsPreset])
async def list_media_presets() -> list[MediaCodecsPreset]:
    """Get all Media codecs presets."""
    rows = await _fetch_all("SELECT * FROM media_codecs_presets ORDER BY name")

    return [
        MediaCodecsPreset(
            id=row["id"],
            name=row["name"],
            browser_type=row.get("browser_type"),
            os_type=row.get("os_type"),
            video_codecs=parse_json(row.get("video_codecs")) or [],
            audio_codecs=parse_json(row.get("audio_codecs")) or [],
            h265_supported=bool(row.get("h265_supported")) if row.get("h265_supported") is not None else None,
            av1_supported=bool(row.get("av1_supported")) if row.get("av1_supported") is not None else None,
            is_default=bool(row.get("is_default")),
        )
        for row in rows
    ]


@router.get("/advanced-presets/defaults")
async def get_default_config() -> dict[str, Any]:
    """
    Get default advanced features configuration.

    Returns a fully populated configuration with sensible defaults
    that can be used as a starting point.
    """
    return {
        "automation": {
            "enabled": True,
            "hide_webdriver": True,
            "hide_chrome_cdc": True,
            "hide_selenium": True,
            "hide_puppeteer": True,
            "hide_playwright": True,
            "fake_plugins": True,
            "fake_plugins_count": 5,
            "fake_mime_types": True,
            "fake_chrome_runtime": True,
            "notification_permission": "prompt",
        },
        "client_hints": {
            "enabled": True,
            "platform": "Windows",
            "platform_version": "15.0.0",
            "architecture": "x86",
            "bitness": "64",
            "mobile": False,
            "brands": [
                {"brand": "Google Chrome", "version": "131"},
                {"brand": "Chromium", "version": "131"},
                {"brand": "Not_A Brand", "version": "24"},
            ],
        },
        "webgpu": {
            "enabled": False,
            "vendor": "Google Inc. (NVIDIA)",
            "architecture": "Ampere",
            "description": "NVIDIA GeForce RTX 3060",
            "noise_enabled": True,
            "noise_level": 0.0001,
        },
        "port_scan_protection": {
            "enabled": True,
            "block_localhost": True,
            "block_private_networks": True,
            "block_link_local": True,
            "blocked_ports": [22, 3389, 5900, 5938, 6881],
            "fail_silently": True,
        },
        "battery": {
            "enabled": False,
            "level": 1.0,
            "charging": True,
            "charging_time": 0,
            "discharging_time": 0,
        },
        "network_info": {
            "enabled": False,
            "effective_type": "4g",
            "type": "wifi",
            "downlink": 10.0,
            "rtt": 50,
            "save_data": False,
        },
        "sensors": {
            "enabled": False,
            "accelerometer": {"enabled": False, "x": 0, "y": 9.8, "z": 0},
            "gyroscope": {"enabled": False, "x": 0, "y": 0, "z": 0},
            "magnetometer": {"enabled": False, "x": 0, "y": 0, "z": -45},
        },
        "preferences": {
            "enabled": False,
            "color_scheme": "light",
            "reduced_motion": "no-preference",
            "contrast": "no-preference",
        },
        "permissions": {
            "enabled": False,
            "geolocation": "prompt",
            "notifications": "prompt",
            "camera": "prompt",
            "microphone": "prompt",
        },
        "speech_synthesis": {
            "enabled": False,
            "match_os": True,
            "voices": [],
        },
        "drm": {
            "enabled": False,
            "widevine_enabled": True,
            "widevine_level": "L1",
            "playready_enabled": False,
            "fairplay_enabled": False,
            "clearkey_enabled": True,
        },
        "privacy_mode": {
            "enabled": True,
            "hide_reduced_storage": True,
            "fake_storage_estimate": True,
            "fake_storage_quota_bytes": 10737418240,
            "normalize_indexeddb": True,
        },
        "display": {
            "enabled": False,
            "color_depth": 24,
            "pixel_depth": 24,
            "color_gamut": "srgb",
            "hdr_enabled": False,
        },
        "hardware_noise": {
            "enabled": True,
            "canvas_noise": 0.0001,
            "webgl_noise": 0.0001,
            "audio_noise": 0.0001,
            "use_session_seed": True,
        },
    }


@router.post("/advanced-presets/validate")
async def validate_advanced_config(config: AdvancedFeaturesConfig) -> dict[str, Any]:
    """
    Validate an advanced features configuration.

    Checks for consistency and potential issues.
    """
    errors = []
    warnings = []

    # Check for consistency issues
    if config.client_hints:
        ch = config.client_hints
        if ch.get("enabled"):
            if ch.get("mobile") and ch.get("platform") == "Windows":
                warnings.append("Mobile Client Hints with Windows platform is unusual")
            if not ch.get("brands"):
                warnings.append("Client Hints enabled but no brands specified")

    if config.webgpu:
        wg = config.webgpu
        if wg.get("enabled"):
            if not wg.get("vendor"):
                errors.append("WebGPU enabled but no vendor specified")

    if config.battery:
        bat = config.battery
        if bat.get("enabled"):
            level = bat.get("level", 1.0)
            if level < 0 or level > 1:
                errors.append("Battery level must be between 0 and 1")

    if config.display:
        disp = config.display
        if disp.get("enabled"):
            valid_depths = [8, 15, 16, 24, 30, 32, 48]
            if disp.get("color_depth") and disp["color_depth"] not in valid_depths:
                errors.append(f"Invalid color depth. Valid values: {valid_depths}")

    return {
        "valid": len(errors) == 0,
        "errors": errors if errors else None,
        "warnings": warnings if warnings else None,
    }
