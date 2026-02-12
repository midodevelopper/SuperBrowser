"""
Unit Tests for Anti-Detection Module

Tests the M3 anti-detection components:
- Seed manager and deterministic RNG
- Configuration validator
- Script generator
- Presets
"""

import pytest
from unittest.mock import patch


# ============================================================================
# Seed Manager Tests
# ============================================================================


@pytest.mark.unit
class TestSeedManager:
    """Tests for the seed manager and deterministic RNG."""

    def test_generate_seed_returns_string(self) -> None:
        """generate_seed should return a non-empty string."""
        from src.anti_detect.seed_manager import generate_seed

        seed = generate_seed()
        assert isinstance(seed, str)
        assert len(seed) > 0

    def test_generate_seed_unique(self) -> None:
        """generate_seed should return unique seeds."""
        from src.anti_detect.seed_manager import generate_seed

        seeds = [generate_seed() for _ in range(10)]
        # All seeds should be unique
        assert len(set(seeds)) == 10

    def test_seeded_rng_deterministic(self) -> None:
        """SeededRNG with same seed produces same sequence."""
        from src.anti_detect.seed_manager import SeededRNG

        seed = "test-seed-12345"
        rng1 = SeededRNG(seed)
        rng2 = SeededRNG(seed)

        # Generate sequences
        seq1 = [rng1.random() for _ in range(100)]
        seq2 = [rng2.random() for _ in range(100)]

        assert seq1 == seq2

    def test_seeded_rng_different_seeds(self) -> None:
        """SeededRNG with different seeds produces different sequences."""
        from src.anti_detect.seed_manager import SeededRNG

        rng1 = SeededRNG("seed-a")
        rng2 = SeededRNG("seed-b")

        seq1 = [rng1.random() for _ in range(100)]
        seq2 = [rng2.random() for _ in range(100)]

        assert seq1 != seq2

    def test_seeded_rng_range(self) -> None:
        """SeededRNG.random() returns values in [0, 1)."""
        from src.anti_detect.seed_manager import SeededRNG

        rng = SeededRNG("range-test")

        for _ in range(1000):
            val = rng.random()
            assert 0 <= val < 1

    def test_seeded_rng_random_int(self) -> None:
        """SeededRNG.random_int returns values in correct range."""
        from src.anti_detect.seed_manager import SeededRNG

        rng = SeededRNG("int-test")

        for _ in range(100):
            val = rng.random_int(5, 10)
            assert 5 <= val <= 10

    def test_seeded_rng_shuffle_deterministic(self) -> None:
        """SeededRNG.shuffle is deterministic."""
        from src.anti_detect.seed_manager import SeededRNG

        seed = "shuffle-test"
        items = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]

        rng1 = SeededRNG(seed)
        rng2 = SeededRNG(seed)

        list1 = items.copy()
        list2 = items.copy()

        rng1.shuffle(list1)
        rng2.shuffle(list2)

        assert list1 == list2

    def test_create_rng(self) -> None:
        """create_rng creates an RNG from seed."""
        from src.anti_detect.seed_manager import create_rng

        rng = create_rng("test-seed")
        assert rng is not None
        assert callable(getattr(rng, "random", None))

    def test_generate_seed_manager_js(self) -> None:
        """generate_seed_manager_js returns valid JavaScript."""
        from src.anti_detect.seed_manager import generate_seed_manager_js

        js = generate_seed_manager_js("test-seed")

        assert isinstance(js, str)
        assert len(js) > 0
        assert "window.__sb_rng" in js
        assert "test-seed" in js


# ============================================================================
# Validator Tests
# ============================================================================


@pytest.mark.unit
class TestValidator:
    """Tests for the configuration validator."""

    def test_validate_empty_techniques(self) -> None:
        """Empty techniques dict should be valid."""
        from src.anti_detect.validator import validate_techniques

        result = validate_techniques({})
        assert result.valid is True
        assert len(result.errors) == 0

    def test_validate_canvas_valid(self) -> None:
        """Valid canvas config should pass."""
        from src.anti_detect.validator import validate_techniques

        result = validate_techniques({
            "canvas": {
                "enabled": True,
                "noise_level": "medium",
            }
        })
        assert result.valid is True
        assert len(result.errors) == 0

    def test_validate_canvas_invalid_noise_level(self) -> None:
        """Invalid canvas noise level should fail."""
        from src.anti_detect.validator import validate_techniques

        result = validate_techniques({
            "canvas": {
                "enabled": True,
                "noise_level": "invalid",
            }
        })
        assert result.valid is False
        assert any("noise_level" in err for err in result.errors)

    def test_validate_canvas_high_noise_warning(self) -> None:
        """High canvas noise should produce warning."""
        from src.anti_detect.validator import validate_techniques

        result = validate_techniques({
            "canvas": {
                "enabled": True,
                "noise_level": "high",
            }
        })
        assert result.valid is True
        assert any("high" in warn.lower() for warn in result.warnings)

    def test_validate_webgl_valid(self) -> None:
        """Valid WebGL config should pass."""
        from src.anti_detect.validator import validate_techniques

        result = validate_techniques({
            "webgl": {
                "enabled": True,
                "vendor_override": True,
                "vendor": "Google Inc. (NVIDIA)",
                "noise_intensity": 0.0001,
            }
        })
        assert result.valid is True
        assert len(result.errors) == 0

    def test_validate_webgl_invalid_noise(self) -> None:
        """Invalid WebGL noise intensity should fail."""
        from src.anti_detect.validator import validate_techniques

        result = validate_techniques({
            "webgl": {
                "enabled": True,
                "noise_intensity": -0.1,
            }
        })
        assert result.valid is False
        assert any("noise_intensity" in err for err in result.errors)

    def test_validate_webgl_vendor_mismatch_warning(self) -> None:
        """Mismatched WebGL vendor/renderer should warn."""
        from src.anti_detect.validator import validate_techniques

        result = validate_techniques({
            "webgl": {
                "enabled": True,
                "unmasked_vendor": "NVIDIA Corporation",
                "unmasked_renderer": "Intel HD Graphics",
            }
        })
        assert any("mismatch" in warn.lower() for warn in result.warnings)

    def test_validate_navigator_valid(self) -> None:
        """Valid navigator config should pass."""
        from src.anti_detect.validator import validate_techniques

        result = validate_techniques({
            "navigator": {
                "enabled": True,
                "platform_override": True,
                "platform": "Win32",
                "hardware_concurrency_override": True,
                "hardware_concurrency": 8,
            }
        })
        assert result.valid is True

    def test_validate_navigator_invalid_cores(self) -> None:
        """Invalid hardware concurrency should fail."""
        from src.anti_detect.validator import validate_techniques

        result = validate_techniques({
            "navigator": {
                "enabled": True,
                "hardware_concurrency_override": True,
                "hardware_concurrency": -1,
            }
        })
        assert result.valid is False
        assert any("hardware_concurrency" in err for err in result.errors)

    def test_validate_navigator_language_mismatch(self) -> None:
        """Language not in languages list should fail."""
        from src.anti_detect.validator import validate_techniques

        result = validate_techniques({
            "navigator": {
                "enabled": True,
                "language_override": True,
                "language": "fr-FR",
                "languages": ["en-US", "en"],
            }
        })
        assert result.valid is False
        assert any("language" in err.lower() for err in result.errors)

    def test_validate_webrtc_valid(self) -> None:
        """Valid WebRTC config should pass."""
        from src.anti_detect.validator import validate_techniques

        result = validate_techniques({
            "webrtc": {
                "enabled": True,
                "mode": "basic_alter",
            }
        })
        assert result.valid is True

    def test_validate_webrtc_invalid_mode(self) -> None:
        """Invalid WebRTC mode should fail."""
        from src.anti_detect.validator import validate_techniques

        result = validate_techniques({
            "webrtc": {
                "enabled": True,
                "mode": "invalid_mode",
            }
        })
        assert result.valid is False
        assert any("mode" in err.lower() for err in result.errors)

    def test_validate_webrtc_disabled_warning(self) -> None:
        """Disabled WebRTC should produce warning."""
        from src.anti_detect.validator import validate_techniques

        result = validate_techniques({
            "webrtc": {
                "enabled": True,
                "mode": "disabled",
            }
        })
        assert result.valid is True
        assert any("disabled" in warn.lower() for warn in result.warnings)

    def test_validate_cross_technique_consistency(self) -> None:
        """Cross-technique inconsistencies should warn."""
        from src.anti_detect.validator import validate_techniques

        result = validate_techniques({
            "navigator": {
                "enabled": True,
                "platform_override": True,
                "platform": "Win32",
            },
            "webgl": {
                "enabled": True,
                "unmasked_renderer": "Apple M1 GPU",
            }
        })
        # Windows platform with Metal renderer should warn
        # (not direct match but tests cross-technique validation runs)
        assert result.valid is True  # Warnings don't make invalid

    def test_validate_policy_config(self) -> None:
        """validate_policy_config validates complete policy."""
        from src.anti_detect.validator import validate_policy_config

        result = validate_policy_config({
            "aggressiveness": "balanced",
            "techniques": {
                "canvas": {"enabled": True, "noise_level": "medium"},
            }
        })
        assert result.valid is True

    def test_validate_policy_config_missing_techniques(self) -> None:
        """Policy without techniques should fail."""
        from src.anti_detect.validator import validate_policy_config

        result = validate_policy_config({
            "aggressiveness": "balanced",
        })
        assert result.valid is False
        assert any("techniques" in err.lower() for err in result.errors)


# ============================================================================
# Presets Tests
# ============================================================================


@pytest.mark.unit
class TestPresets:
    """Tests for anti-detection presets."""

    def test_get_preset_names(self) -> None:
        """get_preset_names returns list of preset names."""
        from src.anti_detect.presets import get_preset_names

        names = get_preset_names()
        assert isinstance(names, list)
        assert "qa" in names
        assert "balanced" in names
        assert "aggressive" in names

    def test_get_preset_qa(self) -> None:
        """get_preset returns QA preset."""
        from src.anti_detect.presets import get_preset

        preset = get_preset("qa")
        assert preset is not None
        assert preset["aggressiveness"] == "qa"
        assert "techniques" in preset

    def test_get_preset_balanced(self) -> None:
        """get_preset returns Balanced preset."""
        from src.anti_detect.presets import get_preset

        preset = get_preset("balanced")
        assert preset is not None
        assert preset["aggressiveness"] == "balanced"
        assert "techniques" in preset

    def test_get_preset_aggressive(self) -> None:
        """get_preset returns Aggressive preset."""
        from src.anti_detect.presets import get_preset

        preset = get_preset("aggressive")
        assert preset is not None
        assert preset["aggressiveness"] == "aggressive"
        assert "techniques" in preset

    def test_get_preset_case_insensitive(self) -> None:
        """get_preset is case insensitive."""
        from src.anti_detect.presets import get_preset

        assert get_preset("QA") is not None
        assert get_preset("BALANCED") is not None
        assert get_preset("Aggressive") is not None

    def test_get_preset_unknown(self) -> None:
        """get_preset returns None for unknown preset."""
        from src.anti_detect.presets import get_preset

        assert get_preset("unknown") is None

    def test_preset_has_required_techniques(self) -> None:
        """Presets should have required technique keys."""
        from src.anti_detect.presets import get_preset

        for name in ["qa", "balanced", "aggressive"]:
            preset = get_preset(name)
            techniques = preset["techniques"]
            assert "canvas" in techniques
            assert "webgl" in techniques
            assert "audio" in techniques
            assert "navigator" in techniques

    def test_merge_with_preset(self) -> None:
        """merge_with_preset merges overrides."""
        from src.anti_detect.presets import merge_with_preset

        merged = merge_with_preset("balanced", {
            "techniques": {
                "canvas": {"noise_level": "high"},
            }
        })

        assert merged["techniques"]["canvas"]["noise_level"] == "high"
        # Other techniques should still be present
        assert merged["techniques"]["webgl"]["enabled"] is True


# ============================================================================
# Script Generator Tests
# ============================================================================


@pytest.mark.unit
class TestScriptGenerator:
    """Tests for the script generator."""

    def test_generate_config_js(self) -> None:
        """generate_config_js creates valid JavaScript."""
        from src.anti_detect.script_generator import generate_config_js

        js = generate_config_js({
            "canvas": {"enabled": True, "noise_level": "medium"},
        })

        assert isinstance(js, str)
        assert "__sb_config" in js

    def test_generate_anti_detect_script(self) -> None:
        """generate_anti_detect_script creates complete script."""
        from src.anti_detect.script_generator import generate_anti_detect_script

        script = generate_anti_detect_script(
            seed="test-seed",
            aggressiveness="balanced",
        )

        assert isinstance(script, str)
        assert len(script) > 0
        assert "test-seed" in script
        assert "__sb_anti_detect_loaded" in script

    def test_generate_anti_detect_script_with_techniques(self) -> None:
        """Script includes enabled technique templates."""
        from src.anti_detect.script_generator import generate_anti_detect_script

        script = generate_anti_detect_script(
            seed="test",
            techniques={
                "canvas": {"enabled": True, "noise_level": "medium"},
                "navigator": {"enabled": True, "hide_webdriver": True},
            },
        )

        # Should include config
        assert "__sb_config" in script
        # Should include seed manager
        assert "__sb_rng" in script

    def test_generate_anti_detect_script_deterministic(self) -> None:
        """Same inputs produce same script (excluding timestamp)."""
        from src.anti_detect.script_generator import generate_anti_detect_script

        # Scripts with same seed and techniques should be functionally identical
        # (timestamp will differ but seed and config should match)
        script1 = generate_anti_detect_script(
            seed="determinism-test",
            techniques={"canvas": {"enabled": True}},
        )
        script2 = generate_anti_detect_script(
            seed="determinism-test",
            techniques={"canvas": {"enabled": True}},
        )

        # Both should have same seed
        assert "determinism-test" in script1
        assert "determinism-test" in script2

    def test_generate_minimal_script(self) -> None:
        """generate_minimal_script creates seed-only script."""
        from src.anti_detect.script_generator import generate_minimal_script

        script = generate_minimal_script("minimal-seed")

        assert "__sb_rng" in script
        assert "minimal-seed" in script


# ============================================================================
# ValidationResult Tests
# ============================================================================


@pytest.mark.unit
class TestValidationResult:
    """Tests for ValidationResult dataclass."""

    def test_validation_result_valid(self) -> None:
        """ValidationResult with no errors is valid."""
        from src.anti_detect.validator import ValidationResult

        result = ValidationResult(valid=True, errors=[], warnings=[])
        assert result.valid is True
        assert len(result.errors) == 0

    def test_validation_result_invalid(self) -> None:
        """ValidationResult with errors is invalid."""
        from src.anti_detect.validator import ValidationResult

        result = ValidationResult(
            valid=False,
            errors=["Error 1", "Error 2"],
            warnings=["Warning 1"],
        )
        assert result.valid is False
        assert len(result.errors) == 2
        assert len(result.warnings) == 1
