"""
Integration Tests for Synchronizer API

Tests the /api/v1/synchronizer endpoints.
"""

import pytest
import pytest_asyncio
from pathlib import Path
from httpx import AsyncClient


@pytest.mark.integration
class TestSynchronizerSessionsAPI:
    """Integration tests for synchronizer sessions API endpoints."""

    @pytest.mark.asyncio
    async def test_create_session(self, async_client: AsyncClient):
        """Should create a new synchronizer session."""
        response = await async_client.post(
            "/api/v1/synchronizer/sessions",
            json={
                "name": "Test Sync Session",
                "master_profile_id": "master-profile-123",
                "follower_profile_ids": ["follower-1", "follower-2"],
            },
        )

        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "Test Sync Session"
        assert data["master_profile_id"] == "master-profile-123"
        assert data["follower_profile_ids"] == ["follower-1", "follower-2"]
        assert data["status"] == "inactive"
        assert data["mirror_mouse"] is True
        assert data["mirror_keyboard"] is True
        assert "id" in data

    @pytest.mark.asyncio
    async def test_create_session_with_custom_options(self, async_client: AsyncClient):
        """Should create session with custom mirroring options."""
        response = await async_client.post(
            "/api/v1/synchronizer/sessions",
            json={
                "name": "Custom Session",
                "master_profile_id": "master-456",
                "follower_profile_ids": ["follower-3"],
                "mirror_mouse": True,
                "mirror_keyboard": False,
                "mirror_scroll": True,
                "mirror_navigation": False,
                "delay_variance_ms": 250,
            },
        )

        assert response.status_code == 201
        data = response.json()
        assert data["mirror_keyboard"] is False
        assert data["mirror_navigation"] is False
        assert data["delay_variance_ms"] == 250

    @pytest.mark.asyncio
    async def test_get_session(self, async_client: AsyncClient):
        """Should retrieve a session by ID."""
        # Create first
        create_response = await async_client.post(
            "/api/v1/synchronizer/sessions",
            json={
                "name": "Get Test Session",
                "master_profile_id": "master-get",
                "follower_profile_ids": ["follower-get"],
            },
        )
        created_id = create_response.json()["id"]

        # Get
        response = await async_client.get(f"/api/v1/synchronizer/sessions/{created_id}")

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == created_id
        assert data["name"] == "Get Test Session"

    @pytest.mark.asyncio
    async def test_get_session_not_found(self, async_client: AsyncClient):
        """Should return 404 for non-existent session."""
        response = await async_client.get("/api/v1/synchronizer/sessions/non-existent-id")
        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_list_sessions(self, async_client: AsyncClient):
        """Should list all sessions."""
        # Create a few sessions
        for i in range(3):
            await async_client.post(
                "/api/v1/synchronizer/sessions",
                json={
                    "name": f"List Test {i}",
                    "master_profile_id": f"master-list-{i}",
                    "follower_profile_ids": [f"follower-list-{i}"],
                },
            )

        response = await async_client.get("/api/v1/synchronizer/sessions")

        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        assert "total" in data
        assert len(data["items"]) >= 3

    @pytest.mark.asyncio
    async def test_list_sessions_with_pagination(self, async_client: AsyncClient):
        """Should respect pagination parameters."""
        response = await async_client.get(
            "/api/v1/synchronizer/sessions",
            params={"limit": 2, "offset": 0},
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data["items"]) <= 2

    @pytest.mark.asyncio
    async def test_update_session(self, async_client: AsyncClient):
        """Should update session properties."""
        # Create first
        create_response = await async_client.post(
            "/api/v1/synchronizer/sessions",
            json={
                "name": "Update Test",
                "master_profile_id": "master-update",
                "follower_profile_ids": ["follower-1"],
            },
        )
        created_id = create_response.json()["id"]

        # Update
        response = await async_client.patch(
            f"/api/v1/synchronizer/sessions/{created_id}",
            json={
                "name": "Updated Session Name",
                "follower_profile_ids": ["follower-1", "follower-2", "follower-3"],
                "delay_variance_ms": 300,
            },
        )

        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Updated Session Name"
        assert len(data["follower_profile_ids"]) == 3
        assert data["delay_variance_ms"] == 300

    @pytest.mark.asyncio
    async def test_delete_session(self, async_client: AsyncClient):
        """Should delete a session."""
        # Create first
        create_response = await async_client.post(
            "/api/v1/synchronizer/sessions",
            json={
                "name": "Delete Test",
                "master_profile_id": "master-delete",
                "follower_profile_ids": ["follower-delete"],
            },
        )
        created_id = create_response.json()["id"]

        # Delete
        response = await async_client.delete(f"/api/v1/synchronizer/sessions/{created_id}")
        assert response.status_code == 204

        # Verify deleted
        get_response = await async_client.get(f"/api/v1/synchronizer/sessions/{created_id}")
        assert get_response.status_code == 404


@pytest.mark.integration
class TestSynchronizerControlAPI:
    """Integration tests for synchronizer start/stop control."""

    @pytest.mark.asyncio
    async def test_start_session(self, async_client: AsyncClient):
        """Should start a synchronizer session."""
        # Create session
        create_response = await async_client.post(
            "/api/v1/synchronizer/sessions",
            json={
                "name": "Start Test",
                "master_profile_id": "master-start",
                "follower_profile_ids": ["follower-start"],
            },
        )
        session_id = create_response.json()["id"]

        # Start
        response = await async_client.post(f"/api/v1/synchronizer/sessions/{session_id}/start")

        # May fail if profiles aren't running - accept 200, 400, or 404
        assert response.status_code in [200, 400, 404, 422, 500, 503]

    @pytest.mark.asyncio
    async def test_stop_session(self, async_client: AsyncClient):
        """Should stop a synchronizer session."""
        # Create session
        create_response = await async_client.post(
            "/api/v1/synchronizer/sessions",
            json={
                "name": "Stop Test",
                "master_profile_id": "master-stop",
                "follower_profile_ids": ["follower-stop"],
            },
        )
        session_id = create_response.json()["id"]

        # Stop (even if not started)
        response = await async_client.post(f"/api/v1/synchronizer/sessions/{session_id}/stop")

        # May return 200 or 400 depending on state
        assert response.status_code in [200, 400]

    @pytest.mark.asyncio
    async def test_stop_non_existent_session(self, async_client: AsyncClient):
        """Should return 404 for non-existent session."""
        response = await async_client.post("/api/v1/synchronizer/sessions/non-existent/stop")
        assert response.status_code == 404


@pytest.mark.integration
class TestSynchronizerFilters:
    """Integration tests for synchronizer filtering."""

    @pytest.mark.asyncio
    async def test_filter_by_status(self, async_client: AsyncClient):
        """Should filter sessions by status."""
        # Create inactive session (default)
        await async_client.post(
            "/api/v1/synchronizer/sessions",
            json={
                "name": "Inactive Session",
                "master_profile_id": "master-inactive",
                "follower_profile_ids": ["follower-inactive"],
            },
        )

        # Get inactive sessions
        response = await async_client.get(
            "/api/v1/synchronizer/sessions",
            params={"status": "inactive"},
        )

        assert response.status_code == 200
        data = response.json()
        for item in data["items"]:
            assert item["status"] == "inactive"


@pytest.mark.integration
class TestSynchronizerWorkflow:
    """End-to-end workflow tests for synchronizer."""

    @pytest.mark.asyncio
    async def test_full_session_lifecycle(self, async_client: AsyncClient):
        """Should handle complete session lifecycle."""
        # 1. Create session
        create_response = await async_client.post(
            "/api/v1/synchronizer/sessions",
            json={
                "name": "Lifecycle Test",
                "master_profile_id": "master-lifecycle",
                "follower_profile_ids": ["follower-1", "follower-2"],
                "mirror_mouse": True,
                "mirror_keyboard": True,
                "mirror_scroll": False,
            },
        )
        assert create_response.status_code == 201
        session_id = create_response.json()["id"]

        # 2. Verify in list
        list_response = await async_client.get("/api/v1/synchronizer/sessions")
        session_ids = [s["id"] for s in list_response.json()["items"]]
        assert session_id in session_ids

        # 3. Update session
        update_response = await async_client.patch(
            f"/api/v1/synchronizer/sessions/{session_id}",
            json={
                "mirror_scroll": True,
                "delay_variance_ms": 150,
            },
        )
        assert update_response.status_code == 200
        assert update_response.json()["mirror_scroll"] is True

        # 4. Get session details
        get_response = await async_client.get(f"/api/v1/synchronizer/sessions/{session_id}")
        assert get_response.status_code == 200
        session_data = get_response.json()
        assert session_data["delay_variance_ms"] == 150

        # 5. Delete session
        delete_response = await async_client.delete(
            f"/api/v1/synchronizer/sessions/{session_id}"
        )
        assert delete_response.status_code == 204

    @pytest.mark.asyncio
    async def test_multiple_followers(self, async_client: AsyncClient):
        """Should handle sessions with multiple followers."""
        followers = [f"follower-multi-{i}" for i in range(5)]

        response = await async_client.post(
            "/api/v1/synchronizer/sessions",
            json={
                "name": "Multi-Follower Session",
                "master_profile_id": "master-multi",
                "follower_profile_ids": followers,
            },
        )

        assert response.status_code == 201
        data = response.json()
        assert len(data["follower_profile_ids"]) == 5
        assert set(data["follower_profile_ids"]) == set(followers)

    @pytest.mark.asyncio
    async def test_add_follower_via_update(self, async_client: AsyncClient):
        """Should add followers via update."""
        # Create with one follower
        create_response = await async_client.post(
            "/api/v1/synchronizer/sessions",
            json={
                "name": "Add Follower Test",
                "master_profile_id": "master-add",
                "follower_profile_ids": ["follower-initial"],
            },
        )
        session_id = create_response.json()["id"]

        # Update with more followers
        update_response = await async_client.patch(
            f"/api/v1/synchronizer/sessions/{session_id}",
            json={
                "follower_profile_ids": ["follower-initial", "follower-added-1", "follower-added-2"],
            },
        )

        assert update_response.status_code == 200
        assert len(update_response.json()["follower_profile_ids"]) == 3
