"""
Anti-Detection Module

Provides fingerprint manipulation and anti-detection capabilities.
M3 milestone implementation.

Components:
- seed_manager: Deterministic RNG for consistent fingerprinting
- presets: Predefined configuration presets (QA/Balanced/Aggressive)
- script_generator: Generates combined JS code for anti-detection
- validator: Validates configurations for consistency
"""

from src.anti_detect.seed_manager import SeededRNG, create_rng, generate_seed
from src.anti_detect.presets import (
    QA_PRESET,
    BALANCED_PRESET,
    AGGRESSIVE_PRESET,
    get_preset,
    get_preset_names,
    merge_with_preset,
)
from src.anti_detect.script_generator import (
    generate_anti_detect_script,
    generate_config_js,
    generate_minimal_script,
)
from src.anti_detect.validator import (
    ValidationResult,
    validate_techniques,
    validate_policy_config,
)

__all__ = [
    # Seed manager
    "SeededRNG",
    "create_rng",
    "generate_seed",
    # Presets
    "QA_PRESET",
    "BALANCED_PRESET",
    "AGGRESSIVE_PRESET",
    "get_preset",
    "get_preset_names",
    "merge_with_preset",
    # Script generator
    "generate_anti_detect_script",
    "generate_config_js",
    "generate_minimal_script",
    # Validator
    "ValidationResult",
    "validate_techniques",
    "validate_policy_config",
]
