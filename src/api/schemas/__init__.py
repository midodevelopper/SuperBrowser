"""
API Schemas Package

Provides Pydantic models for API request/response validation.
"""

from src.api.schemas.profiles import (
    CloneRequest,
    ErrorDetail,
    ErrorResponse,
    PaginatedProfiles,
    ProfileCreateRequest,
    ProfileResponse,
    ProfileUpdateRequest,
    RunStatusResponse,
    StartRequest,
    StartResponse,
)

from src.api.schemas.advanced_features import (
    AdvancedFeaturesConfig,
    AutomationMaskingConfig,
    BatteryConfig,
    ClientHintsConfig,
    CookieRobotConfig,
    DisplayConfig,
    DNSConfig,
    DRMConfig,
    HardwareNoiseConfig,
    KeyboardLayoutConfig,
    MediaCodecsConfig,
    NetworkInfoConfig,
    PermissionsConfig,
    PortScanProtectionConfig,
    PreferencesConfig,
    PrivacyModeConfig,
    SensorsConfig,
    SpeechSynthesisConfig,
    TLSFingerprintConfig,
    WebGPUConfig,
    get_default_advanced_config,
    validate_advanced_config,
)

__all__ = [
    # Profile schemas
    "ProfileCreateRequest",
    "ProfileUpdateRequest",
    "ProfileResponse",
    "PaginatedProfiles",
    "StartRequest",
    "StartResponse",
    "RunStatusResponse",
    "CloneRequest",
    "ErrorDetail",
    "ErrorResponse",
    # Advanced features schemas
    "AdvancedFeaturesConfig",
    "AutomationMaskingConfig",
    "BatteryConfig",
    "ClientHintsConfig",
    "CookieRobotConfig",
    "DisplayConfig",
    "DNSConfig",
    "DRMConfig",
    "HardwareNoiseConfig",
    "KeyboardLayoutConfig",
    "MediaCodecsConfig",
    "NetworkInfoConfig",
    "PermissionsConfig",
    "PortScanProtectionConfig",
    "PreferencesConfig",
    "PrivacyModeConfig",
    "SensorsConfig",
    "SpeechSynthesisConfig",
    "TLSFingerprintConfig",
    "WebGPUConfig",
    "get_default_advanced_config",
    "validate_advanced_config",
]
