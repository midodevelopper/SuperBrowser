"""
Integration Tests for Profiles API

Tests the /api/v1/profiles endpoints.
M1: Full CRUD implementation with profile lifecycle.
"""

import pytest
from fastapi.testclient import TestClient


@pytest.mark.integration
class TestProfilesListEndpoint:
    """Tests for the profiles list endpoint."""

    def test_list_profiles_returns_200(self, client: TestClient) -> None:
        """List profiles endpoint should return 200 OK."""
        response = client.get("/api/v1/profiles")
        assert response.status_code == 200

    def test_list_profiles_returns_paginated_response(
        self, client: TestClient
    ) -> None:
        """List profiles should return paginated response structure."""
        response = client.get("/api/v1/profiles")
        data = response.json()

        assert "items" in data
        assert "total" in data
        assert "limit" in data
        assert "offset" in data
        assert "has_more" in data

    def test_list_profiles_respects_limit(self, client: TestClient) -> None:
        """List profiles should respect limit parameter."""
        response = client.get("/api/v1/profiles", params={"limit": 50})
        data = response.json()

        assert data["limit"] == 50

    def test_list_profiles_respects_offset(self, client: TestClient) -> None:
        """List profiles should respect offset parameter."""
        response = client.get("/api/v1/profiles", params={"offset": 10})
        data = response.json()

        assert data["offset"] == 10


@pytest.mark.integration
class TestProfilesCRUD:
    """Tests for profile CRUD operations."""

    def test_create_profile_returns_201(self, client: TestClient) -> None:
        """Create profile should return 201 Created."""
        response = client.post(
            "/api/v1/profiles",
            json={"name": "Test Profile", "config": {}},
        )

        assert response.status_code == 201
        data = response.json()
        assert "id" in data
        assert data["name"] == "Test Profile"
        assert "user_data_dir" in data
        assert "created_at" in data

    def test_create_profile_with_all_fields(self, client: TestClient) -> None:
        """Create profile with all optional fields."""
        response = client.post(
            "/api/v1/profiles",
            json={
                "name": "Full Profile",
                "group_name": "test-group",
                "tags": ["tag1", "tag2"],
                "config": {"viewport": {"width": 1920, "height": 1080}},
            },
        )

        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "Full Profile"
        assert data["group_name"] == "test-group"
        assert data["tags"] == ["tag1", "tag2"]
        assert data["config"]["viewport"]["width"] == 1920

    def test_get_profile_returns_200(self, client: TestClient) -> None:
        """Get profile by ID should return 200."""
        # First create a profile
        create_response = client.post(
            "/api/v1/profiles",
            json={"name": "Get Test Profile"},
        )
        profile_id = create_response.json()["id"]

        # Then get it
        response = client.get(f"/api/v1/profiles/{profile_id}")
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == profile_id
        assert data["name"] == "Get Test Profile"

    def test_get_nonexistent_profile_returns_404(self, client: TestClient) -> None:
        """Get nonexistent profile should return 404."""
        response = client.get("/api/v1/profiles/nonexistent-id")
        assert response.status_code == 404

    def test_update_profile_returns_200(self, client: TestClient) -> None:
        """Update profile should return 200."""
        # Create a profile
        create_response = client.post(
            "/api/v1/profiles",
            json={"name": "Update Test Profile"},
        )
        profile_id = create_response.json()["id"]

        # Update it
        response = client.put(
            f"/api/v1/profiles/{profile_id}",
            json={"name": "Updated Profile Name"},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Updated Profile Name"

    def test_delete_profile_returns_204(self, client: TestClient) -> None:
        """Delete profile should return 204 No Content."""
        # Create a profile
        create_response = client.post(
            "/api/v1/profiles",
            json={"name": "Delete Test Profile"},
        )
        profile_id = create_response.json()["id"]

        # Delete it
        response = client.delete(f"/api/v1/profiles/{profile_id}")
        assert response.status_code == 204

        # Verify it's gone
        get_response = client.get(f"/api/v1/profiles/{profile_id}")
        assert get_response.status_code == 404

    def test_delete_nonexistent_profile_returns_404(self, client: TestClient) -> None:
        """Delete nonexistent profile should return 404."""
        response = client.delete("/api/v1/profiles/nonexistent-id")
        assert response.status_code == 404


@pytest.mark.integration
class TestProfileClone:
    """Tests for profile cloning."""

    def test_clone_profile_returns_201(self, client: TestClient) -> None:
        """Clone profile should return 201 Created."""
        # Create source profile
        create_response = client.post(
            "/api/v1/profiles",
            json={
                "name": "Source Profile",
                "group_name": "clone-test",
                "tags": ["original"],
            },
        )
        source_id = create_response.json()["id"]

        # Clone it
        response = client.post(
            f"/api/v1/profiles/{source_id}/clone",
            json={"new_name": "Cloned Profile"},
        )
        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "Cloned Profile"
        assert data["id"] != source_id
        assert data["group_name"] == "clone-test"
        assert data["tags"] == ["original"]

    def test_clone_nonexistent_profile_returns_404(self, client: TestClient) -> None:
        """Clone nonexistent profile should return 404."""
        response = client.post(
            "/api/v1/profiles/nonexistent-id/clone",
            json={"new_name": "Cloned Profile"},
        )
        assert response.status_code == 404


@pytest.mark.integration
class TestProfileStatusEndpoint:
    """Tests for the profile status endpoint."""

    def test_profile_status_returns_structure(self, client: TestClient) -> None:
        """Profile status should return expected structure."""
        # Create a profile first
        create_response = client.post(
            "/api/v1/profiles",
            json={"name": "Status Test Profile"},
        )
        profile_id = create_response.json()["id"]

        response = client.get(f"/api/v1/profiles/{profile_id}/status")
        assert response.status_code == 200
        data = response.json()

        assert "profile_id" in data
        assert "status" in data
        assert data["status"] == "stopped"  # Not running yet

    def test_nonexistent_profile_status_returns_404(self, client: TestClient) -> None:
        """Status of nonexistent profile should return 404."""
        response = client.get("/api/v1/profiles/nonexistent-id/status")
        assert response.status_code == 404


@pytest.mark.integration
class TestProfileStartStopEndpoints:
    """Tests for profile start/stop endpoints."""

    def test_start_nonexistent_profile_returns_404(self, client: TestClient) -> None:
        """Start nonexistent profile should return 404."""
        response = client.post("/api/v1/profiles/nonexistent-id/start")
        assert response.status_code == 404

    def test_stop_nonexistent_profile_returns_404(self, client: TestClient) -> None:
        """Stop nonexistent profile should return 404."""
        response = client.post("/api/v1/profiles/nonexistent-id/stop")
        assert response.status_code == 404

    def test_stop_not_running_profile_returns_400(self, client: TestClient) -> None:
        """Stop profile that isn't running should return 400."""
        # Create a profile (but don't start it)
        create_response = client.post(
            "/api/v1/profiles",
            json={"name": "Stop Test Profile"},
        )
        profile_id = create_response.json()["id"]

        # Try to stop it
        response = client.post(f"/api/v1/profiles/{profile_id}/stop")
        assert response.status_code == 400
        data = response.json()
        assert data["detail"]["code"] == "PROFILE_NOT_RUNNING"


@pytest.mark.integration
class TestProfileFiltering:
    """Tests for profile list filtering."""

    def test_filter_by_group(self, client: TestClient) -> None:
        """Filter profiles by group name."""
        # Create profiles in different groups
        client.post(
            "/api/v1/profiles",
            json={"name": "Group A Profile", "group_name": "group-a"},
        )
        client.post(
            "/api/v1/profiles",
            json={"name": "Group B Profile", "group_name": "group-b"},
        )

        # Filter by group
        response = client.get("/api/v1/profiles", params={"group": "group-a"})
        assert response.status_code == 200
        data = response.json()

        # All returned profiles should be in group-a
        for profile in data["items"]:
            if profile["group_name"]:  # Skip profiles without group
                assert profile["group_name"] == "group-a"
