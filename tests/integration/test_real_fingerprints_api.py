"""
Integration Tests for Real Fingerprints API

Tests the /api/v1/real-fingerprints endpoints.
"""

import pytest
import pytest_asyncio
from pathlib import Path
from httpx import AsyncClient


@pytest.mark.integration
class TestRealFingerprintsAPI:
    """Integration tests for real fingerprints API endpoints."""

    @pytest.fixture
    def sample_fingerprint_data(self) -> dict:
        """Sample fingerprint data for testing."""
        return {
            "canvas": {"hash": "abc123"},
            "webgl": {"vendor": "Google Inc. (NVIDIA)"},
            "audio": {"hash": "def456"},
            "fonts": ["Arial", "Calibri"],
            "screen": {"width": 1920, "height": 1080},
            "navigator": {"platform": "Win32", "language": "en-US"},
        }

    @pytest.mark.asyncio
    async def test_create_fingerprint(self, async_client: AsyncClient, sample_fingerprint_data):
        """Should create a new real fingerprint via API."""
        response = await async_client.post(
            "/api/v1/real-fingerprints",
            json={
                "platform": "windows",
                "browser": "chrome",
                "fingerprint_json": sample_fingerprint_data,
                "name": "Test Fingerprint",
                "browser_version": "120.0",
                "canvas_hash": "abc123",
            },
        )

        assert response.status_code == 201
        data = response.json()
        assert data["platform"] == "windows"
        assert data["browser"] == "chrome"
        assert data["name"] == "Test Fingerprint"
        assert data["canvas_hash"] == "abc123"
        assert "id" in data

    @pytest.mark.asyncio
    async def test_get_fingerprint(self, async_client: AsyncClient, sample_fingerprint_data):
        """Should retrieve a fingerprint by ID."""
        # Create first
        create_response = await async_client.post(
            "/api/v1/real-fingerprints",
            json={
                "platform": "macos",
                "browser": "safari",
                "fingerprint_json": sample_fingerprint_data,
            },
        )
        created_id = create_response.json()["id"]

        # Get
        response = await async_client.get(f"/api/v1/real-fingerprints/{created_id}")

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == created_id
        assert data["platform"] == "macos"
        assert data["browser"] == "safari"
        assert "fingerprint_json" in data

    @pytest.mark.asyncio
    async def test_get_fingerprint_not_found(self, async_client: AsyncClient):
        """Should return 404 for non-existent fingerprint."""
        response = await async_client.get("/api/v1/real-fingerprints/non-existent-id")
        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_list_fingerprints(self, async_client: AsyncClient, sample_fingerprint_data):
        """Should list fingerprints with pagination."""
        # Create a few fingerprints
        for i in range(3):
            await async_client.post(
                "/api/v1/real-fingerprints",
                json={
                    "platform": "windows",
                    "browser": "chrome",
                    "fingerprint_json": sample_fingerprint_data,
                    "name": f"List Test {i}",
                },
            )

        response = await async_client.get(
            "/api/v1/real-fingerprints",
            params={"limit": 10, "offset": 0},
        )

        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        assert "total" in data
        assert len(data["items"]) >= 3

    @pytest.mark.asyncio
    async def test_list_fingerprints_with_filters(
        self, async_client: AsyncClient, sample_fingerprint_data
    ):
        """Should filter fingerprints by platform and browser."""
        # Create fingerprints for different platforms
        await async_client.post(
            "/api/v1/real-fingerprints",
            json={
                "platform": "linux",
                "browser": "firefox",
                "fingerprint_json": sample_fingerprint_data,
            },
        )
        await async_client.post(
            "/api/v1/real-fingerprints",
            json={
                "platform": "windows",
                "browser": "edge",
                "fingerprint_json": sample_fingerprint_data,
            },
        )

        # Filter by platform
        response = await async_client.get(
            "/api/v1/real-fingerprints",
            params={"platform": "linux"},
        )

        assert response.status_code == 200
        data = response.json()
        for item in data["items"]:
            assert item["platform"] == "linux"

    @pytest.mark.asyncio
    async def test_bulk_import(self, async_client: AsyncClient, sample_fingerprint_data):
        """Should bulk import fingerprints."""
        response = await async_client.post(
            "/api/v1/real-fingerprints/bulk",
            json={
                "fingerprints": [
                    {
                        "platform": "windows",
                        "browser": "chrome",
                        "fingerprint_json": sample_fingerprint_data,
                    },
                    {
                        "platform": "macos",
                        "browser": "safari",
                        "fingerprint_json": sample_fingerprint_data,
                    },
                    {
                        "platform": "linux",
                        "browser": "firefox",
                        "fingerprint_json": sample_fingerprint_data,
                    },
                ],
                "source": "bulk_import_test",
            },
        )

        assert response.status_code == 201
        data = response.json()
        assert data["success_count"] == 3
        assert data["failed_count"] == 0
        assert data["total"] == 3

    @pytest.mark.asyncio
    async def test_delete_fingerprint(self, async_client: AsyncClient, sample_fingerprint_data):
        """Should delete a fingerprint."""
        # Create first
        create_response = await async_client.post(
            "/api/v1/real-fingerprints",
            json={
                "platform": "windows",
                "browser": "chrome",
                "fingerprint_json": sample_fingerprint_data,
            },
        )
        created_id = create_response.json()["id"]

        # Delete
        response = await async_client.delete(f"/api/v1/real-fingerprints/{created_id}")
        assert response.status_code == 204

        # Verify deleted
        get_response = await async_client.get(f"/api/v1/real-fingerprints/{created_id}")
        assert get_response.status_code == 404

    @pytest.mark.asyncio
    async def test_assign_fingerprint_to_profile(
        self, async_client: AsyncClient, sample_fingerprint_data
    ):
        """Should assign a fingerprint to a profile."""
        # Create fingerprint
        create_response = await async_client.post(
            "/api/v1/real-fingerprints",
            json={
                "platform": "windows",
                "browser": "chrome",
                "fingerprint_json": sample_fingerprint_data,
            },
        )
        created_id = create_response.json()["id"]

        # Assign
        response = await async_client.post(
            f"/api/v1/real-fingerprints/{created_id}/assign",
            json={"profile_id": "test-profile-123"},
        )

        assert response.status_code == 200
        assert response.json()["message"] == "Fingerprint assigned successfully"

        # Verify assignment
        get_response = await async_client.get(f"/api/v1/real-fingerprints/{created_id}")
        assert get_response.json()["reserved_by_profile_id"] == "test-profile-123"

    @pytest.mark.asyncio
    async def test_release_fingerprint(self, async_client: AsyncClient, sample_fingerprint_data):
        """Should release a fingerprint from a profile."""
        # Create and assign
        create_response = await async_client.post(
            "/api/v1/real-fingerprints",
            json={
                "platform": "windows",
                "browser": "chrome",
                "fingerprint_json": sample_fingerprint_data,
            },
        )
        created_id = create_response.json()["id"]
        await async_client.post(
            f"/api/v1/real-fingerprints/{created_id}/assign",
            json={"profile_id": "test-profile-456"},
        )

        # Release
        response = await async_client.delete(f"/api/v1/real-fingerprints/{created_id}/assign")

        assert response.status_code == 200
        assert response.json()["message"] == "Fingerprint released successfully"

        # Verify released
        get_response = await async_client.get(f"/api/v1/real-fingerprints/{created_id}")
        assert get_response.json()["reserved_by_profile_id"] is None

    @pytest.mark.asyncio
    async def test_get_stats(self, async_client: AsyncClient, sample_fingerprint_data):
        """Should return fingerprint statistics."""
        # Create some fingerprints
        for platform in ["windows", "macos", "linux"]:
            await async_client.post(
                "/api/v1/real-fingerprints",
                json={
                    "platform": platform,
                    "browser": "chrome",
                    "fingerprint_json": sample_fingerprint_data,
                },
            )

        response = await async_client.get("/api/v1/real-fingerprints/stats")

        assert response.status_code == 200
        data = response.json()
        assert "total" in data
        assert "available" in data
        assert "reserved" in data
        assert "by_platform" in data
        assert "by_browser" in data
        assert data["total"] >= 3

    @pytest.mark.asyncio
    async def test_exclusive_fingerprint_conflict(
        self, async_client: AsyncClient, sample_fingerprint_data
    ):
        """Should prevent assigning exclusive fingerprint to multiple profiles."""
        # Create exclusive fingerprint
        create_response = await async_client.post(
            "/api/v1/real-fingerprints",
            json={
                "platform": "windows",
                "browser": "chrome",
                "fingerprint_json": sample_fingerprint_data,
                "is_exclusive": True,
            },
        )
        created_id = create_response.json()["id"]

        # First assignment
        response1 = await async_client.post(
            f"/api/v1/real-fingerprints/{created_id}/assign",
            json={"profile_id": "profile-1"},
        )
        assert response1.status_code == 200

        # Second assignment should fail
        response2 = await async_client.post(
            f"/api/v1/real-fingerprints/{created_id}/assign",
            json={"profile_id": "profile-2"},
        )
        assert response2.status_code == 409

    @pytest.mark.asyncio
    async def test_available_only_filter(self, async_client: AsyncClient, sample_fingerprint_data):
        """Should filter to only available fingerprints."""
        # Create and reserve one fingerprint
        create_response = await async_client.post(
            "/api/v1/real-fingerprints",
            json={
                "platform": "windows",
                "browser": "chrome",
                "fingerprint_json": sample_fingerprint_data,
            },
        )
        reserved_id = create_response.json()["id"]
        await async_client.post(
            f"/api/v1/real-fingerprints/{reserved_id}/assign",
            json={"profile_id": "some-profile"},
        )

        # Create another available one
        await async_client.post(
            "/api/v1/real-fingerprints",
            json={
                "platform": "windows",
                "browser": "chrome",
                "fingerprint_json": sample_fingerprint_data,
            },
        )

        # Get available only
        response = await async_client.get(
            "/api/v1/real-fingerprints",
            params={"available_only": True},
        )

        assert response.status_code == 200
        data = response.json()
        for item in data["items"]:
            assert item["reserved_by_profile_id"] is None
