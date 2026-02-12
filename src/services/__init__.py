"""
Services Module

Contains external service integrations and utilities.
"""

from src.services.ip_geolocation import (
    IPGeolocationService,
    GeoLocationResult,
    fill_config_from_ip,
)
from src.services.config_migration import (
    ConfigMigrationService,
    migrate_config,
    needs_migration,
    get_migration_info,
    CURRENT_CONFIG_VERSION,
)
from src.services.profile_templates import (
    ProfileTemplateService,
    ProfileTemplate,
    TemplateCategory,
    ALL_TEMPLATES,
)
from src.services.batch_testing import (
    BatchTestingService,
    TestPlatform,
    TestPlatformConfig,
    PlatformTestResult,
    BatchTestResult,
    TEST_PLATFORMS,
    PLATFORMS_BY_ID,
)

__all__ = [
    "IPGeolocationService",
    "GeoLocationResult",
    "fill_config_from_ip",
    "ConfigMigrationService",
    "migrate_config",
    "needs_migration",
    "get_migration_info",
    "CURRENT_CONFIG_VERSION",
    "ProfileTemplateService",
    "ProfileTemplate",
    "TemplateCategory",
    "ALL_TEMPLATES",
    "BatchTestingService",
    "TestPlatform",
    "TestPlatformConfig",
    "PlatformTestResult",
    "BatchTestResult",
    "TEST_PLATFORMS",
    "PLATFORMS_BY_ID",
]
