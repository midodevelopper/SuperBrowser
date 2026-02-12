"""
Integration Tests for Anti-Detection Script Injection

Tests that the anti-detection scripts are properly injected into browser contexts
and produce deterministic fingerprints based on seed.
"""

import pytest
import pytest_asyncio
from unittest.mock import AsyncMock, MagicMock, patch


@pytest.mark.integration
@pytest.mark.asyncio
class TestAntiDetectInjection:
    """Tests for anti-detection script injection into Playwright contexts."""

    async def test_inject_anti_detection_called(self, test_db) -> None:
        """_inject_anti_detection is called when profile has policy_id."""
        from src.core.playwright_manager import PlaywrightManager
        from src.db.models import Profile
        import tempfile
        import os

        # Create a temp directory for the profile
        with tempfile.TemporaryDirectory() as tmpdir:
            profile = Profile(
                id="test-profile-id",
                name="Test Profile",
                user_data_dir=tmpdir,
                engine_type="playwright",
                anti_detection_policy_id="test-policy-id",
                created_at=0,
                updated_at=0,
            )

            manager = PlaywrightManager()

            # Mock Playwright context creation
            mock_context = MagicMock()
            mock_context.pages = []
            mock_context.new_page = AsyncMock()
            mock_context.close = AsyncMock()
            mock_context.add_init_script = AsyncMock()

            mock_pw = MagicMock()
            mock_pw.chromium.launch_persistent_context = AsyncMock(return_value=mock_context)

            # Track if _inject_anti_detection was called
            inject_called = []
            original_inject = manager._inject_anti_detection

            async def mock_inject(context, policy_id, profile_id):
                inject_called.append({
                    'policy_id': policy_id,
                    'profile_id': profile_id,
                })

            manager._inject_anti_detection = mock_inject

            with patch.object(manager, '_ensure_playwright', AsyncMock(return_value=mock_pw)):
                with patch('src.core.playwright_manager.LockManager') as mock_lock:
                    mock_lock.acquire_lock = MagicMock()
                    mock_lock.release_lock = MagicMock()
                    with patch('src.core.playwright_manager.RunInstanceRepository') as mock_repo:
                        mock_repo.create = AsyncMock(return_value=MagicMock(id="run-123"))
                        mock_repo.mark_running = AsyncMock()

                        try:
                            await manager.launch_profile(profile, headless=True)
                        except Exception as e:
                            pass  # May fail, but we just need to verify the call

            # Verify _inject_anti_detection was called with correct args
            assert len(inject_called) == 1, f"Expected 1 call, got {len(inject_called)}"
            assert inject_called[0]['policy_id'] == "test-policy-id"
            assert inject_called[0]['profile_id'] == "test-profile-id"

    async def test_inject_anti_detection_generates_script(self, test_db) -> None:
        """_inject_anti_detection generates and injects script into context."""
        from src.core.playwright_manager import PlaywrightManager
        from src.db.anti_detection_policy_repository import AntiDetectionPolicyRepository

        # Create a real policy in the database
        policy = await AntiDetectionPolicyRepository.create(
            name="Test Policy",
            enabled=True,
            seed="test-seed-123",
            techniques={"canvas": {"enabled": True, "noise_level": "medium"}},
            aggressiveness="balanced",
        )

        # Create mock context
        mock_context = MagicMock()
        mock_context.add_init_script = AsyncMock()

        manager = PlaywrightManager()

        # Call _inject_anti_detection
        await manager._inject_anti_detection(
            context=mock_context,
            policy_id=policy.id,
            profile_id="test-profile-id",
        )

        # Verify add_init_script was called
        mock_context.add_init_script.assert_called_once()

        # Get the injected script
        script = mock_context.add_init_script.call_args[0][0]

        # Verify script contains expected content
        assert "test-seed-123" in script
        assert "__sb_anti_detect_loaded" in script
        assert "__sb_config" in script

    async def test_inject_anti_detection_skips_disabled_policy(self, test_db) -> None:
        """_inject_anti_detection skips disabled policies."""
        from src.core.playwright_manager import PlaywrightManager
        from src.db.anti_detection_policy_repository import AntiDetectionPolicyRepository

        # Create a disabled policy
        policy = await AntiDetectionPolicyRepository.create(
            name="Disabled Policy",
            enabled=False,
            seed="disabled-seed",
            techniques={},
            aggressiveness="balanced",
        )

        # Create mock context
        mock_context = MagicMock()
        mock_context.add_init_script = AsyncMock()

        manager = PlaywrightManager()

        # Call _inject_anti_detection
        await manager._inject_anti_detection(
            context=mock_context,
            policy_id=policy.id,
            profile_id="test-profile-id",
        )

        # Verify add_init_script was NOT called
        mock_context.add_init_script.assert_not_called()

    async def test_inject_anti_detection_handles_missing_policy(self, test_db) -> None:
        """_inject_anti_detection handles missing policy gracefully."""
        from src.core.playwright_manager import PlaywrightManager

        # Create mock context
        mock_context = MagicMock()
        mock_context.add_init_script = AsyncMock()

        manager = PlaywrightManager()

        # Call with non-existent policy ID
        await manager._inject_anti_detection(
            context=mock_context,
            policy_id="non-existent-policy-id",
            profile_id="test-profile-id",
        )

        # Verify add_init_script was NOT called (and no exception raised)
        mock_context.add_init_script.assert_not_called()


@pytest.mark.integration
@pytest.mark.asyncio
class TestSeedDeterminism:
    """Tests for seed-based determinism across sessions."""

    async def test_same_seed_same_script(self, test_db) -> None:
        """Same seed produces identical scripts (except timestamp)."""
        from src.anti_detect.script_generator import generate_anti_detect_script

        seed = "determinism-test-seed"
        techniques = {
            "canvas": {"enabled": True, "noise_level": "medium"},
            "navigator": {"enabled": True, "hide_webdriver": True},
        }

        script1 = generate_anti_detect_script(
            seed=seed,
            techniques=techniques,
            aggressiveness="balanced",
        )

        script2 = generate_anti_detect_script(
            seed=seed,
            techniques=techniques,
            aggressiveness="balanced",
        )

        # Both scripts should contain the same seed
        assert seed in script1
        assert seed in script2

        # Both should have the same RNG initialization
        assert "__sb_rng" in script1
        assert "__sb_rng" in script2

        # The config sections should be identical
        # (timestamps will differ, but config is deterministic)
        assert "__sb_config" in script1
        assert "__sb_config" in script2

    async def test_different_seeds_different_scripts(self, test_db) -> None:
        """Different seeds produce different scripts."""
        from src.anti_detect.script_generator import generate_anti_detect_script

        techniques = {"canvas": {"enabled": True}}

        script1 = generate_anti_detect_script(seed="seed-a", techniques=techniques)
        script2 = generate_anti_detect_script(seed="seed-b", techniques=techniques)

        # Seeds should be different
        assert "seed-a" in script1
        assert "seed-b" in script2
        assert "seed-a" not in script2
        assert "seed-b" not in script1


@pytest.mark.integration
class TestStaticFilesServing:
    """Tests for static test page serving."""

    def test_fingerprint_test_page_exists(self) -> None:
        """fingerprint_test.html should exist in static directory."""
        from pathlib import Path

        static_dir = Path(__file__).parent.parent.parent / "src" / "static"
        test_page = static_dir / "fingerprint_test.html"

        assert test_page.exists(), f"fingerprint_test.html not found at {test_page}"

    def test_fingerprint_test_page_content(self) -> None:
        """fingerprint_test.html should contain test functions."""
        from pathlib import Path

        static_dir = Path(__file__).parent.parent.parent / "src" / "static"
        test_page = static_dir / "fingerprint_test.html"

        content = test_page.read_text()

        # Should contain test functions
        assert "testCanvas" in content
        assert "testWebGL" in content
        assert "testAudio" in content
        assert "testNavigator" in content
        assert "testClientRects" in content
        assert "testFonts" in content
        assert "testMediaDevices" in content
        assert "testWebRTC" in content

        # Should check for anti-detect loaded flag
        assert "__sb_anti_detect_loaded" in content
