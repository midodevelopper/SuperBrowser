"""
Database Models

Defines Pydantic models that map to SQLite database tables.
All models use TEXT PRIMARY KEY with UUID strings and INTEGER
for timestamps (unix epoch seconds).
"""

import json
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field, field_serializer, field_validator


def generate_uuid() -> str:
    """Generate a new UUID string."""
    return str(uuid4())


def current_timestamp() -> int:
    """Get current unix timestamp in seconds."""
    return int(datetime.now(timezone.utc).timestamp())


# ============================================================================
# Settings Model
# ============================================================================


class Setting(BaseModel):
    """Key-value setting stored in the settings table."""

    key: str
    value: str | None = None


# ============================================================================
# Profile Model
# ============================================================================


class Profile(BaseModel):
    """Browser profile model."""

    id: str = Field(default_factory=generate_uuid)
    name: str
    group_name: str | None = None
    tags: list[str] | None = None
    user_data_dir: str
    engine_type: str = "playwright"
    config_json: dict[str, Any] | None = None
    anti_detection_policy_id: str | None = None
    tls_profile_id: str | None = None
    dns_resolver_id: str | None = None
    native_shim_id: str | None = None
    os_helper_action_id: str | None = None
    created_at: int = Field(default_factory=current_timestamp)
    updated_at: int = Field(default_factory=current_timestamp)

    @field_serializer("tags")
    def serialize_tags(self, tags: list[str] | None) -> str | None:
        """Serialize tags list to JSON string for storage."""
        return json.dumps(tags) if tags else None

    @field_serializer("config_json")
    def serialize_config(self, config: dict[str, Any] | None) -> str | None:
        """Serialize config dict to JSON string for storage."""
        return json.dumps(config) if config else None


# ============================================================================
# Anti-Detection Policy Model
# ============================================================================


class AntiDetectionPolicy(BaseModel):
    """Anti-detection policy model."""

    id: str = Field(default_factory=generate_uuid)
    name: str
    enabled: bool = False
    seed: str | None = None
    techniques_json: dict[str, Any] | None = None
    aggressiveness: str = "balanced"
    last_test_json: dict[str, Any] | None = None
    created_at: int = Field(default_factory=current_timestamp)

    @field_serializer("techniques_json", "last_test_json")
    def serialize_json_fields(self, value: dict[str, Any] | None) -> str | None:
        """Serialize dict fields to JSON string for storage."""
        return json.dumps(value) if value else None


# ============================================================================
# Run Instance Model
# ============================================================================


class RunInstance(BaseModel):
    """Profile run instance tracking model."""

    id: str = Field(default_factory=generate_uuid)
    profile_id: str | None = None  # Can be NULL for orphaned runs
    pid: int | None = None
    status: str = "STARTING"  # STARTING, RUNNING, STOPPED, FAILED
    start_ts: int = Field(default_factory=current_timestamp)
    end_ts: int | None = None
    log_path: str | None = None
    error_message: str | None = None


# ============================================================================
# TLS Profile Model
# ============================================================================


class TLSProfile(BaseModel):
    """TLS/JA3 profile model."""

    id: str = Field(default_factory=generate_uuid)
    name: str
    ja3_config_json: dict[str, Any] | None = None
    description: str | None = None
    created_at: int = Field(default_factory=current_timestamp)

    @field_serializer("ja3_config_json")
    def serialize_ja3_config(self, value: dict[str, Any] | None) -> str | None:
        """Serialize JA3 config to JSON string for storage."""
        return json.dumps(value) if value else None


# ============================================================================
# DNS Resolver Model
# ============================================================================


class DNSResolver(BaseModel):
    """DNS resolver configuration model."""

    id: str = Field(default_factory=generate_uuid)
    name: str
    resolver_json: dict[str, Any] | None = None
    created_at: int = Field(default_factory=current_timestamp)

    @field_serializer("resolver_json")
    def serialize_resolver(self, value: dict[str, Any] | None) -> str | None:
        """Serialize resolver config to JSON string for storage."""
        return json.dumps(value) if value else None


# ============================================================================
# Native Shim Instance Model
# ============================================================================


class NativeShimInstance(BaseModel):
    """NativeShim per-profile instance model."""

    id: str = Field(default_factory=generate_uuid)
    profile_id: str
    shim_port: int
    shim_pid: int | None = None
    config_json: dict[str, Any] | None = None
    created_at: int = Field(default_factory=current_timestamp)

    @field_serializer("config_json")
    def serialize_config(self, value: dict[str, Any] | None) -> str | None:
        """Serialize config to JSON string for storage."""
        return json.dumps(value) if value else None


# ============================================================================
# OS Helper Action Model
# ============================================================================


class OSHelperAction(BaseModel):
    """OS helper action tracking model."""

    id: str = Field(default_factory=generate_uuid)
    profile_id: str
    action_type: str  # mac_change, device_name, firewall_rule
    params_json: dict[str, Any] | None = None
    original_value: str | None = None
    status: str = "pending"  # pending, applied, rolled_back, failed
    created_at: int = Field(default_factory=current_timestamp)
    updated_at: int = Field(default_factory=current_timestamp)

    @field_serializer("params_json")
    def serialize_params(self, value: dict[str, Any] | None) -> str | None:
        """Serialize params to JSON string for storage."""
        return json.dumps(value) if value else None


# ============================================================================
# Fingerprint DB Entry Model
# ============================================================================


class FingerprintDBEntry(BaseModel):
    """Fingerprint database entry model."""

    id: str = Field(default_factory=generate_uuid)
    platform: str  # windows, macos, linux
    location_hint: str | None = None
    fingerprint_json: dict[str, Any] | None = None
    source: str | None = None  # imported_by_user, generated
    created_at: int = Field(default_factory=current_timestamp)

    @field_serializer("fingerprint_json")
    def serialize_fingerprint(self, value: dict[str, Any] | None) -> str | None:
        """Serialize fingerprint to JSON string for storage."""
        return json.dumps(value) if value else None


# ============================================================================
# Audit Event Model
# ============================================================================


class AuditEvent(BaseModel):
    """Audit event model."""

    id: str = Field(default_factory=generate_uuid)
    ts: int = Field(default_factory=current_timestamp)
    event_type: str
    actor: str  # cli, api, user, system
    profile_id: str | None = None
    details_json: dict[str, Any] | None = None

    @field_serializer("details_json")
    def serialize_details(self, value: dict[str, Any] | None) -> str | None:
        """Serialize details to JSON string for storage."""
        return json.dumps(value) if value else None


# ============================================================================
# Job Model
# ============================================================================


class Job(BaseModel):
    """Background job model."""

    id: str = Field(default_factory=generate_uuid)
    type: str  # bulk_create, export, import, etc.
    status: str = "queued"  # queued, running, completed, failed
    meta_json: dict[str, Any] | None = None
    created_at: int = Field(default_factory=current_timestamp)
    updated_at: int = Field(default_factory=current_timestamp)

    @field_serializer("meta_json")
    def serialize_meta(self, value: dict[str, Any] | None) -> str | None:
        """Serialize meta to JSON string for storage."""
        return json.dumps(value) if value else None


# ============================================================================
# Fingerprint Test Model
# ============================================================================


class FingerprintTest(BaseModel):
    """Fingerprint test result model for tracking profile testing history."""

    id: str = Field(default_factory=generate_uuid)
    profile_id: str
    test_url: str
    tested_at: int = Field(default_factory=current_timestamp)
    total_tests: int = 0
    passed: int = 0
    failed: int = 0
    pass_rate: float = 0.0
    script_loaded: bool = False
    navigator_overridden: bool = False
    webgl_poisoned: bool = False
    canvas_protected: bool = False
    audio_protected: bool = False
    media_protected: bool = False
    results_json: list[dict[str, Any]] | None = None
    error: str | None = None

    @field_serializer("results_json")
    def serialize_results(self, value: list[dict[str, Any]] | None) -> str | None:
        """Serialize results list to JSON string for storage."""
        return json.dumps(value) if value else None
