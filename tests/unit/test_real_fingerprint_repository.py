"""
Unit Tests for Real Fingerprint Repository

Tests the database operations for importing and managing real device fingerprints.
"""

import pytest
import pytest_asyncio
from pathlib import Path


@pytest.mark.unit
class TestRealFingerprintRepository:
    """Tests for RealFingerprintRepository."""

    @pytest_asyncio.fixture
    async def repository(self, test_db: Path):
        """Get the repository after migrations are applied."""
        from src.db.real_fingerprint_repository import RealFingerprintRepository
        return RealFingerprintRepository

    @pytest.fixture
    def sample_fingerprint_data(self) -> dict:
        """Sample fingerprint data for testing."""
        return {
            "canvas": {
                "hash": "abc123",
                "dataURL": "data:image/png;base64,..."
            },
            "webgl": {
                "vendor": "Google Inc. (NVIDIA)",
                "renderer": "ANGLE (NVIDIA, GeForce RTX 3080)"
            },
            "audio": {
                "hash": "def456"
            },
            "fonts": ["Arial", "Calibri", "Times New Roman"],
            "screen": {
                "width": 1920,
                "height": 1080,
                "colorDepth": 24
            },
            "navigator": {
                "platform": "Win32",
                "language": "en-US",
                "hardwareConcurrency": 8
            }
        }

    @pytest.mark.asyncio
    async def test_create_fingerprint(self, repository, sample_fingerprint_data):
        """Should create a new fingerprint record."""
        fp = await repository.create(
            platform="windows",
            browser="chrome",
            fingerprint_json=sample_fingerprint_data,
            name="Test Fingerprint 1",
            browser_version="120.0.6099.109",
            os_version="Windows 11",
            canvas_hash="abc123",
            webgl_hash="xyz789",
            source="test",
        )

        assert fp is not None
        assert fp.id is not None
        assert fp.platform == "windows"
        assert fp.browser == "chrome"
        assert fp.name == "Test Fingerprint 1"
        assert fp.browser_version == "120.0.6099.109"
        assert fp.canvas_hash == "abc123"
        assert fp.fingerprint_json == sample_fingerprint_data
        assert fp.usage_count == 0
        assert fp.reserved_by_profile_id is None

    @pytest.mark.asyncio
    async def test_get_by_id(self, repository, sample_fingerprint_data):
        """Should retrieve a fingerprint by ID."""
        created = await repository.create(
            platform="macos",
            browser="safari",
            fingerprint_json=sample_fingerprint_data,
            name="macOS Safari FP",
        )

        retrieved = await repository.get_by_id(created.id)

        assert retrieved is not None
        assert retrieved.id == created.id
        assert retrieved.platform == "macos"
        assert retrieved.browser == "safari"

    @pytest.mark.asyncio
    async def test_get_by_id_not_found(self, repository):
        """Should return None for non-existent ID."""
        result = await repository.get_by_id("non-existent-id")
        assert result is None

    @pytest.mark.asyncio
    async def test_get_all_with_filters(self, repository, sample_fingerprint_data):
        """Should filter fingerprints by platform and browser."""
        # Create multiple fingerprints
        await repository.create(
            platform="windows",
            browser="chrome",
            fingerprint_json=sample_fingerprint_data,
        )
        await repository.create(
            platform="windows",
            browser="firefox",
            fingerprint_json=sample_fingerprint_data,
        )
        await repository.create(
            platform="linux",
            browser="chrome",
            fingerprint_json=sample_fingerprint_data,
        )

        # Filter by platform
        windows_fps, windows_count = await repository.get_all(platform="windows")
        assert all(fp.platform == "windows" for fp in windows_fps)

        # Filter by browser
        chrome_fps, chrome_count = await repository.get_all(browser="chrome")
        assert all(fp.browser == "chrome" for fp in chrome_fps)

        # Filter by both
        win_chrome_fps, _ = await repository.get_all(platform="windows", browser="chrome")
        assert all(fp.platform == "windows" and fp.browser == "chrome" for fp in win_chrome_fps)

    @pytest.mark.asyncio
    async def test_assign_to_profile(self, repository, sample_fingerprint_data, test_profile):
        """Should assign a fingerprint to a profile."""
        fp = await repository.create(
            platform="windows",
            browser="chrome",
            fingerprint_json=sample_fingerprint_data,
        )

        profile_id = test_profile["id"]
        success = await repository.assign_to_profile(fp.id, profile_id)

        assert success is True

        # Verify assignment
        updated = await repository.get_by_id(fp.id)
        assert updated.reserved_by_profile_id == profile_id
        assert updated.usage_count == 1

    @pytest.mark.asyncio
    async def test_assign_exclusive_fingerprint_fails_if_reserved(self, repository, sample_fingerprint_data, test_profile):
        """Should fail to assign exclusive fingerprint already reserved by another profile."""
        from src.db.profile_repository import ProfileRepository

        # Create a second profile for this test
        profile2 = await ProfileRepository.create(
            name="Second Test Profile",
            group_name="test-group",
            tags=["test"],
            config={},
        )

        try:
            fp = await repository.create(
                platform="windows",
                browser="chrome",
                fingerprint_json=sample_fingerprint_data,
                is_exclusive=True,
            )

            # First assignment to profile 1
            success1 = await repository.assign_to_profile(fp.id, test_profile["id"])
            assert success1 is True

            # Second assignment to profile 2 should fail (exclusive already reserved)
            success2 = await repository.assign_to_profile(fp.id, profile2.id)
            assert success2 is False
        finally:
            # Cleanup second profile
            await ProfileRepository.delete(profile2.id)

    @pytest.mark.asyncio
    async def test_release_from_profile(self, repository, sample_fingerprint_data, test_profile):
        """Should release a fingerprint from its profile."""
        fp = await repository.create(
            platform="windows",
            browser="chrome",
            fingerprint_json=sample_fingerprint_data,
        )

        await repository.assign_to_profile(fp.id, test_profile["id"])
        released = await repository.release_from_profile(fp.id)

        assert released is True

        updated = await repository.get_by_id(fp.id)
        assert updated.reserved_by_profile_id is None

    @pytest.mark.asyncio
    async def test_bulk_import(self, repository, sample_fingerprint_data):
        """Should import multiple fingerprints at once."""
        fingerprints = [
            {
                "platform": "windows",
                "browser": "chrome",
                "fingerprint_json": sample_fingerprint_data,
                "name": "Bulk Import 1",
            },
            {
                "platform": "macos",
                "browser": "safari",
                "fingerprint_json": sample_fingerprint_data,
                "name": "Bulk Import 2",
            },
            {
                "platform": "linux",
                "browser": "firefox",
                "fingerprint_json": sample_fingerprint_data,
                "name": "Bulk Import 3",
            },
        ]

        success_count, fail_count = await repository.bulk_import(
            fingerprints, source="bulk_test"
        )

        assert success_count == 3
        assert fail_count == 0

    @pytest.mark.asyncio
    async def test_delete_fingerprint(self, repository, sample_fingerprint_data):
        """Should delete a fingerprint."""
        fp = await repository.create(
            platform="windows",
            browser="chrome",
            fingerprint_json=sample_fingerprint_data,
        )

        deleted = await repository.delete(fp.id)
        assert deleted is True

        retrieved = await repository.get_by_id(fp.id)
        assert retrieved is None

    @pytest.mark.asyncio
    async def test_get_stats(self, repository, sample_fingerprint_data, test_profile):
        """Should return correct statistics."""
        # Create fingerprints with different states
        fp1 = await repository.create(
            platform="windows",
            browser="chrome",
            fingerprint_json=sample_fingerprint_data,
        )
        await repository.create(
            platform="windows",
            browser="firefox",
            fingerprint_json=sample_fingerprint_data,
            is_exclusive=True,
        )
        fp3 = await repository.create(
            platform="macos",
            browser="safari",
            fingerprint_json=sample_fingerprint_data,
        )

        # Reserve one
        await repository.assign_to_profile(fp1.id, test_profile["id"])

        stats = await repository.get_stats()

        assert stats.total >= 3
        assert stats.reserved >= 1
        assert stats.available >= 2
        assert "windows" in stats.by_platform
        assert "chrome" in stats.by_browser

    @pytest.mark.asyncio
    async def test_get_by_profile(self, repository, sample_fingerprint_data, test_profile):
        """Should get fingerprint assigned to a profile."""
        fp = await repository.create(
            platform="windows",
            browser="chrome",
            fingerprint_json=sample_fingerprint_data,
        )

        profile_id = test_profile["id"]
        await repository.assign_to_profile(fp.id, profile_id)

        assigned = await repository.get_by_profile(profile_id)

        assert assigned is not None
        assert assigned.id == fp.id
        assert assigned.reserved_by_profile_id == profile_id

    @pytest.mark.asyncio
    async def test_available_only_filter(self, repository, sample_fingerprint_data, test_profile):
        """Should filter to only available fingerprints."""
        fp1 = await repository.create(
            platform="windows",
            browser="chrome",
            fingerprint_json=sample_fingerprint_data,
        )
        await repository.create(
            platform="windows",
            browser="chrome",
            fingerprint_json=sample_fingerprint_data,
        )

        # Reserve first one
        await repository.assign_to_profile(fp1.id, test_profile["id"])

        available_fps, _ = await repository.get_all(available_only=True)

        # None of the available ones should be reserved
        for fp in available_fps:
            assert fp.reserved_by_profile_id is None
