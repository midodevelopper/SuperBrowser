"""
Config Version Migration Service

Handles automatic migration of profile configurations from older versions
to the current schema version. Ensures backwards compatibility while
allowing schema evolution.
"""

from typing import Any, Callable
from copy import deepcopy

import structlog

logger = structlog.get_logger(__name__)

# Current config schema version
CURRENT_CONFIG_VERSION = 2

# Type for migration functions
MigrationFunc = Callable[[dict[str, Any]], dict[str, Any]]


def migrate_v0_to_v1(config: dict[str, Any]) -> dict[str, Any]:
    """
    Migrate from version 0 (no version) to version 1.

    Changes:
    - Add _version field
    - Normalize field names (snake_case)
    - Add default nested objects if missing
    """
    migrated = deepcopy(config)

    # Set version
    migrated["_version"] = 1

    # Ensure all nested config objects exist with defaults
    if "viewport" not in migrated:
        migrated["viewport"] = {
            "width": 1920,
            "height": 1080,
            "devicePixelRatio": 1.0,
        }

    if "navigator" not in migrated:
        migrated["navigator"] = {
            "platform": "Win32",
            "hardware_concurrency": 8,
            "device_memory": 8,
            "do_not_track": False,
            "languages": ["en-US", "en"],
        }

    if "geolocation" not in migrated:
        migrated["geolocation"] = {
            "enabled": False,
            "behaviour": "prompt",
        }

    if "webrtc" not in migrated:
        migrated["webrtc"] = {
            "enabled": True,
            "mode": "basic_alter",
        }

    if "webgl" not in migrated:
        migrated["webgl"] = {
            "enabled": True,
            "vendor_override": True,
            "renderer_override": True,
            "shader_noise": True,
        }

    if "canvas" not in migrated:
        migrated["canvas"] = {
            "enabled": True,
            "mode": "noise",
        }

    if "audio" not in migrated:
        migrated["audio"] = {
            "enabled": True,
            "mode": "noise",
        }

    if "fonts" not in migrated:
        migrated["fonts"] = {
            "masking_enabled": True,
            "font_count": 50,
        }

    if "media" not in migrated:
        migrated["media"] = {
            "mask_devices": True,
            "microphones": 1,
            "cameras": 1,
            "speakers": 1,
        }

    if "clientrects" not in migrated:
        migrated["clientrects"] = {
            "enabled": True,
            "noise_level": 0.1,
        }

    # Normalize old field names if present
    field_renames = {
        "userAgent": "user_agent",
        "timezoneId": "timezone_id",
        "operatingSystem": "operating_system",
        "fingerprintSeed": "fingerprint_seed",
    }

    for old_name, new_name in field_renames.items():
        if old_name in migrated and new_name not in migrated:
            migrated[new_name] = migrated.pop(old_name)
        elif old_name in migrated:
            del migrated[old_name]

    # Normalize navigator field names
    nav = migrated.get("navigator", {})
    nav_renames = {
        "hardwareConcurrency": "hardware_concurrency",
        "deviceMemory": "device_memory",
        "doNotTrack": "do_not_track",
    }
    for old_name, new_name in nav_renames.items():
        if old_name in nav and new_name not in nav:
            nav[new_name] = nav.pop(old_name)
        elif old_name in nav:
            del nav[old_name]

    logger.debug("migrated_config_v0_to_v1")
    return migrated


def migrate_v1_to_v2(config: dict[str, Any]) -> dict[str, Any]:
    """
    Migrate from version 1 to version 2.

    Changes:
    - Add webgl_image and webgl_metadata sections
    - Add browser_features section
    - Add fill_*_based_on_ip flags
    - Ensure proxy section exists
    - Add noise_intensity to webgl if missing
    """
    migrated = deepcopy(config)

    # Update version
    migrated["_version"] = 2

    # Add webgl_image section
    if "webgl_image" not in migrated:
        migrated["webgl_image"] = {
            "enabled": True,
            "mode": "noise",
        }

    # Add webgl_metadata section
    if "webgl_metadata" not in migrated:
        migrated["webgl_metadata"] = {
            "enabled": True,
            "mode": "noise",
        }

    # Add browser_features section
    if "browser_features" not in migrated:
        migrated["browser_features"] = {
            "allow_webcam_access": False,
            "active_session_lock": True,
            "show_profile_name": False,
        }

    # Add proxy section
    if "proxy" not in migrated:
        migrated["proxy"] = {
            "server": None,
            "username": None,
            "password": None,
        }

    # Add fill_*_based_on_ip flags
    if "fill_timezone_based_on_ip" not in migrated:
        migrated["fill_timezone_based_on_ip"] = False

    # Add to navigator
    nav = migrated.get("navigator", {})
    if "fill_language_based_on_ip" not in nav:
        nav["fill_language_based_on_ip"] = False
    migrated["navigator"] = nav

    # Add to geolocation
    geo = migrated.get("geolocation", {})
    if "fill_based_on_ip" not in geo:
        geo["fill_based_on_ip"] = False
    if "accuracy" not in geo:
        geo["accuracy"] = 100
    migrated["geolocation"] = geo

    # Add noise_intensity to webgl
    webgl = migrated.get("webgl", {})
    if "noise_intensity" not in webgl:
        webgl["noise_intensity"] = 0.0001
    if "unmasked_vendor" not in webgl:
        webgl["unmasked_vendor"] = "NVIDIA Corporation"
    if "unmasked_renderer" not in webgl:
        webgl["unmasked_renderer"] = ""
    migrated["webgl"] = webgl

    # Add unicode_glyphs_protection to fonts
    fonts = migrated.get("fonts", {})
    if "unicode_glyphs_protection" not in fonts:
        fonts["unicode_glyphs_protection"] = False
    migrated["fonts"] = fonts

    logger.debug("migrated_config_v1_to_v2")
    return migrated


# Migration registry: maps (from_version, to_version) to migration function
MIGRATIONS: dict[tuple[int, int], MigrationFunc] = {
    (0, 1): migrate_v0_to_v1,
    (1, 2): migrate_v1_to_v2,
}


def get_config_version(config: dict[str, Any] | None) -> int:
    """
    Get the version of a config.

    Args:
        config: Configuration dictionary

    Returns:
        int: Version number (0 if no version field)
    """
    if config is None:
        return CURRENT_CONFIG_VERSION

    return config.get("_version", 0)


def migrate_config(
    config: dict[str, Any] | None,
    target_version: int | None = None,
) -> tuple[dict[str, Any] | None, int, int, list[str]]:
    """
    Migrate a configuration to the target version.

    Args:
        config: Configuration to migrate
        target_version: Target version (defaults to CURRENT_CONFIG_VERSION)

    Returns:
        Tuple of (migrated_config, original_version, final_version, applied_migrations)
    """
    if config is None:
        return None, 0, 0, []

    if target_version is None:
        target_version = CURRENT_CONFIG_VERSION

    current_version = get_config_version(config)
    original_version = current_version
    applied_migrations = []

    # If already at or above target version, return as-is
    if current_version >= target_version:
        return config, original_version, current_version, []

    migrated = deepcopy(config)

    # Apply migrations in sequence
    while current_version < target_version:
        next_version = current_version + 1
        migration_key = (current_version, next_version)

        if migration_key not in MIGRATIONS:
            logger.warning(
                "migration_not_found",
                from_version=current_version,
                to_version=next_version,
            )
            break

        migration_func = MIGRATIONS[migration_key]
        migrated = migration_func(migrated)
        applied_migrations.append(f"v{current_version} -> v{next_version}")
        current_version = next_version

        logger.info(
            "config_migration_applied",
            from_version=current_version - 1,
            to_version=current_version,
        )

    return migrated, original_version, current_version, applied_migrations


def needs_migration(config: dict[str, Any] | None) -> bool:
    """
    Check if a config needs migration.

    Args:
        config: Configuration to check

    Returns:
        bool: True if migration is needed
    """
    if config is None:
        return False

    return get_config_version(config) < CURRENT_CONFIG_VERSION


def get_migration_info(config: dict[str, Any] | None) -> dict[str, Any]:
    """
    Get information about pending migrations for a config.

    Args:
        config: Configuration to check

    Returns:
        dict: Migration info including current version and pending migrations
    """
    if config is None:
        return {
            "current_version": 0,
            "target_version": CURRENT_CONFIG_VERSION,
            "needs_migration": False,
            "pending_migrations": [],
        }

    current_version = get_config_version(config)
    pending = []

    v = current_version
    while v < CURRENT_CONFIG_VERSION:
        next_v = v + 1
        if (v, next_v) in MIGRATIONS:
            pending.append(f"v{v} -> v{next_v}")
        v = next_v

    return {
        "current_version": current_version,
        "target_version": CURRENT_CONFIG_VERSION,
        "needs_migration": current_version < CURRENT_CONFIG_VERSION,
        "pending_migrations": pending,
    }


class ConfigMigrationService:
    """Service for managing config migrations."""

    @staticmethod
    def migrate(config: dict[str, Any] | None) -> dict[str, Any] | None:
        """
        Migrate a config to the current version.

        Args:
            config: Configuration to migrate

        Returns:
            Migrated configuration
        """
        migrated, _, _, _ = migrate_config(config)
        return migrated

    @staticmethod
    def migrate_with_info(
        config: dict[str, Any] | None
    ) -> tuple[dict[str, Any] | None, dict[str, Any]]:
        """
        Migrate a config and return migration info.

        Args:
            config: Configuration to migrate

        Returns:
            Tuple of (migrated_config, migration_info)
        """
        migrated, original, final, applied = migrate_config(config)

        info = {
            "original_version": original,
            "final_version": final,
            "migrations_applied": applied,
            "was_migrated": len(applied) > 0,
        }

        return migrated, info

    @staticmethod
    def get_current_version() -> int:
        """Get the current config schema version."""
        return CURRENT_CONFIG_VERSION

    @staticmethod
    def needs_migration(config: dict[str, Any] | None) -> bool:
        """Check if a config needs migration."""
        return needs_migration(config)

    @staticmethod
    def get_info(config: dict[str, Any] | None) -> dict[str, Any]:
        """Get migration info for a config."""
        return get_migration_info(config)
