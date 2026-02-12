"""
M2 Feature Tests

Tests for M2 milestone features:
- Session export/import/restore
- Cookie management
- Bookmarks management
- Extension packs
- Bulk create profiles
"""

import json
import os
import pytest
from pathlib import Path

# Test data
TEST_PROFILE_NAME = "M2 Test Profile"


class TestSessionExport:
    """Tests for session export endpoint."""

    def test_export_requires_running_profile(self, client, test_profile_id: str):
        """Export should fail if profile is not running."""
        response = client.post(
            "/api/v1/sessions/export",
            data={"profile_id": test_profile_id},
        )
        # Profile not running
        assert response.status_code in (400, 404)
        if response.status_code == 400:
            assert "NOT_RUNNING" in response.text


class TestSessionImport:
    """Tests for session import endpoint."""

    def test_import_creates_profile_if_not_specified(self, client):
        """Import should create new profile if profile_id not specified."""
        storage_state = {
            "cookies": [
                {
                    "name": "test_cookie",
                    "value": "test_value",
                    "domain": "example.com",
                    "path": "/",
                }
            ],
            "origins": [],
        }

        response = client.post(
            "/api/v1/sessions/import",
            files={"file": ("state.json", json.dumps(storage_state).encode(), "application/json")},
            data={"profile_name": "Imported Test Profile"},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["profile_id"]
        assert data["imported_cookies"] == 1

    def test_import_invalid_json(self, client):
        """Import should fail with invalid JSON."""
        response = client.post(
            "/api/v1/sessions/import",
            files={"file": ("state.json", b"not valid json", "application/json")},
        )
        assert response.status_code == 400
        assert "INVALID" in response.text


class TestBookmarks:
    """Tests for bookmark management."""

    def test_create_bookmark(self, client, test_profile_id: str):
        """Test creating a bookmark."""
        response = client.post(
            f"/api/v1/profiles/{test_profile_id}/bookmarks",
            json={
                "name": "Test Bookmark",
                "url": "https://example.com",
                "folder": "Test Folder",
            },
        )
        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "Test Bookmark"
        assert data["url"] == "https://example.com"
        assert data["folder"] == "Test Folder"

    def test_list_bookmarks(self, client, test_profile_id: str):
        """Test listing bookmarks."""
        # Create a bookmark first
        client.post(
            f"/api/v1/profiles/{test_profile_id}/bookmarks",
            json={"name": "List Test", "url": "https://test.com"},
        )

        response = client.get(f"/api/v1/profiles/{test_profile_id}/bookmarks")
        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        assert "total" in data
        assert data["total"] >= 1

    def test_delete_bookmark(self, client, test_profile_id: str):
        """Test deleting a bookmark."""
        # Create a bookmark
        create_response = client.post(
            f"/api/v1/profiles/{test_profile_id}/bookmarks",
            json={"name": "Delete Test", "url": "https://delete.com"},
        )
        bookmark_id = create_response.json()["id"]

        # Delete it
        response = client.delete(
            f"/api/v1/profiles/{test_profile_id}/bookmarks/{bookmark_id}"
        )
        assert response.status_code == 204

        # Verify deleted
        get_response = client.get(
            f"/api/v1/profiles/{test_profile_id}/bookmarks/{bookmark_id}"
        )
        assert get_response.status_code == 404


class TestExtensionPacks:
    """Tests for extension pack management."""

    def test_create_extension_pack(self, client):
        """Test creating an extension pack."""
        import uuid

        response = client.post(
            "/api/v1/extension-packs",
            json={
                "name": f"Test Pack {uuid.uuid4().hex[:8]}",
                "description": "A test extension pack",
                "extensions": [
                    {"path": "/path/to/extension", "enabled": True}
                ],
            },
        )
        assert response.status_code == 201
        data = response.json()
        assert "Test Pack" in data["name"]
        assert len(data["extensions"]) == 1

    def test_list_extension_packs(self, client):
        """Test listing extension packs."""
        response = client.get("/api/v1/extension-packs")
        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        assert "total" in data

    def test_attach_pack_to_profile(self, client, test_profile_id: str):
        """Test attaching an extension pack to a profile."""
        import uuid

        # Create a pack first
        pack_response = client.post(
            "/api/v1/extension-packs",
            json={"name": f"Attach Test Pack {uuid.uuid4().hex[:8]}", "extensions": []},
        )
        pack_id = pack_response.json()["id"]

        # Attach to profile
        response = client.post(
            f"/api/v1/profiles/{test_profile_id}/extension-packs/{pack_id}",
            json={"enabled": True},
        )
        assert response.status_code == 201

        # Verify attached
        list_response = client.get(
            f"/api/v1/profiles/{test_profile_id}/extension-packs"
        )
        assert list_response.status_code == 200


class TestBulkCreate:
    """Tests for bulk profile creation."""

    def test_bulk_create_json(self, client):
        """Test bulk creating profiles from JSON."""
        import uuid

        suffix = uuid.uuid4().hex[:8]
        response = client.post(
            "/api/v1/profiles/bulk",
            json={
                "profiles": [
                    {"name": f"Bulk Profile 1 {suffix}", "group_name": "Bulk Group"},
                    {"name": f"Bulk Profile 2 {suffix}", "group_name": "Bulk Group"},
                    {"name": f"Bulk Profile 3 {suffix}", "tags": ["test", "bulk"]},
                ]
            },
        )
        assert response.status_code == 201
        data = response.json()
        assert data["created"] == 3
        assert data["failed"] == 0
        assert len(data["profiles"]) == 3

    def test_bulk_create_csv(self, client):
        """Test bulk creating profiles from CSV."""
        import uuid

        suffix = uuid.uuid4().hex[:8]
        csv_content = f"""name,group_name,tags
CSV Profile 1 {suffix},CSV Group,"tag1,tag2"
CSV Profile 2 {suffix},CSV Group,tag3
CSV Profile 3 {suffix},,
"""
        response = client.post(
            "/api/v1/profiles/bulk/csv",
            files={"file": ("profiles.csv", csv_content.encode(), "text/csv")},
        )
        assert response.status_code == 201
        data = response.json()
        assert data["created"] == 3
        assert data["failed"] == 0

    def test_bulk_create_csv_with_errors(self, client):
        """Test bulk create handles errors gracefully."""
        import uuid

        suffix = uuid.uuid4().hex[:8]
        csv_content = f"""name,group_name
Valid Profile {suffix},Group
,Invalid No Name
Another Valid {suffix},Group
"""
        response = client.post(
            "/api/v1/profiles/bulk/csv",
            files={"file": ("profiles.csv", csv_content.encode(), "text/csv")},
        )
        assert response.status_code == 201
        data = response.json()
        assert data["created"] == 2
        assert data["failed"] == 1
        assert len(data["errors"]) == 1


# Fixtures

@pytest.fixture
def app():
    """Create test app."""
    from src.api.main import create_app

    return create_app()


@pytest.fixture
def client(app):
    """Provide test client with auth."""
    from fastapi.testclient import TestClient

    TEST_AUTH_TOKEN = os.environ.get("SB_DEV_TOKEN", "local-token-placeholder")

    with TestClient(app) as test_client:
        test_client.headers["X-Local-Token"] = TEST_AUTH_TOKEN
        yield test_client


@pytest.fixture
def test_profile_id(client) -> str:
    """Create a test profile and return its ID."""
    import uuid

    response = client.post(
        "/api/v1/profiles",
        json={"name": f"{TEST_PROFILE_NAME} {uuid.uuid4().hex[:8]}", "config": {}},
    )
    return response.json()["id"]
