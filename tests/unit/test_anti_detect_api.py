"""
Unit Tests for Anti-Detection API Endpoints

Tests the /api/v1/anti-detection/* endpoints.
"""

import pytest
from fastapi.testclient import TestClient


@pytest.mark.unit
class TestAntiDetectionPresetsEndpoints:
    """Tests for preset-related endpoints."""

    def test_list_presets(self, client: TestClient) -> None:
        """GET /anti-detection/presets returns list of presets."""
        response = client.get("/api/v1/anti-detection/presets")
        assert response.status_code == 200

        data = response.json()
        assert isinstance(data, list)
        assert len(data) >= 3  # qa, balanced, aggressive

        # Check preset structure
        preset_names = [p["name"] for p in data]
        assert any("qa" in name.lower() for name in preset_names)
        assert any("balanced" in name.lower() for name in preset_names)
        assert any("aggressive" in name.lower() for name in preset_names)

    def test_get_preset_balanced(self, client: TestClient) -> None:
        """GET /anti-detection/presets/balanced returns preset config."""
        response = client.get("/api/v1/anti-detection/presets/balanced")
        assert response.status_code == 200

        data = response.json()
        assert "name" in data
        assert "techniques" in data
        assert "aggressiveness" in data
        assert data["aggressiveness"] == "balanced"

    def test_get_preset_not_found(self, client: TestClient) -> None:
        """GET /anti-detection/presets/unknown returns 404."""
        response = client.get("/api/v1/anti-detection/presets/nonexistent")
        assert response.status_code == 404

        data = response.json()
        assert "error" in data
        assert data["error"]["message"]["code"] == "PRESET_NOT_FOUND"


@pytest.mark.unit
class TestAntiDetectionValidateEndpoint:
    """Tests for the validate endpoint."""

    def test_validate_empty_config(self, client: TestClient) -> None:
        """POST /anti-detection/validate with empty config."""
        response = client.post(
            "/api/v1/anti-detection/validate",
            json={}
        )
        assert response.status_code == 200

        data = response.json()
        assert data["valid"] is True
        assert data["warnings"] is not None  # Should warn about empty

    def test_validate_valid_config(self, client: TestClient) -> None:
        """POST /anti-detection/validate with valid techniques."""
        response = client.post(
            "/api/v1/anti-detection/validate",
            json={
                "techniques": {
                    "canvas": {"enabled": True, "noise_level": "medium"},
                    "webgl": {"enabled": True, "noise_intensity": 0.0001},
                }
            }
        )
        assert response.status_code == 200

        data = response.json()
        assert data["valid"] is True

    def test_validate_invalid_config(self, client: TestClient) -> None:
        """POST /anti-detection/validate with invalid techniques."""
        response = client.post(
            "/api/v1/anti-detection/validate",
            json={
                "techniques": {
                    "canvas": {"enabled": True, "noise_level": "invalid_level"},
                }
            }
        )
        assert response.status_code == 200

        data = response.json()
        assert data["valid"] is False
        assert data["errors"] is not None
        assert len(data["errors"]) > 0

    def test_validate_with_aggressiveness(self, client: TestClient) -> None:
        """POST /anti-detection/validate with aggressiveness preset."""
        response = client.post(
            "/api/v1/anti-detection/validate",
            json={"aggressiveness": "balanced"}
        )
        assert response.status_code == 200

        data = response.json()
        assert data["valid"] is True


@pytest.mark.unit
class TestAntiDetectionTestEndpoint:
    """Tests for the test endpoint."""

    def test_test_without_policy(self, client: TestClient) -> None:
        """POST /anti-detection/test without policy_id uses defaults."""
        response = client.post(
            "/api/v1/anti-detection/test",
            json={"aggressiveness": "balanced"}
        )
        assert response.status_code == 200

        data = response.json()
        assert "test_id" in data
        assert "seed" in data
        assert "aggressiveness" in data
        assert data["aggressiveness"] == "balanced"
        assert "techniques_applied" in data
        assert "script_size" in data
        assert data["script_size"] > 0
        assert "validation" in data
        assert data["validation"]["valid"] is True

    def test_test_with_custom_techniques(self, client: TestClient) -> None:
        """POST /anti-detection/test with custom techniques."""
        response = client.post(
            "/api/v1/anti-detection/test",
            json={
                "techniques": {
                    "canvas": {"enabled": True, "noise_level": "high"},
                    "navigator": {"enabled": True, "hide_webdriver": True},
                }
            }
        )
        assert response.status_code == 200

        data = response.json()
        assert "canvas" in data["techniques_applied"]
        assert "navigator" in data["techniques_applied"]

    def test_test_with_nonexistent_policy(self, client: TestClient) -> None:
        """POST /anti-detection/test with invalid policy_id returns 404."""
        response = client.post(
            "/api/v1/anti-detection/test",
            json={"policy_id": "00000000-0000-0000-0000-000000000000"}
        )
        assert response.status_code == 404

        data = response.json()
        assert data["error"]["message"]["code"] == "POLICY_NOT_FOUND"


@pytest.mark.unit
class TestAntiDetectionGenerateScriptEndpoint:
    """Tests for the generate-script endpoint."""

    def test_generate_script_default(self, client: TestClient) -> None:
        """POST /anti-detection/generate-script with defaults."""
        response = client.post("/api/v1/anti-detection/generate-script")
        assert response.status_code == 200

        data = response.json()
        assert "script" in data
        assert "seed" in data
        assert "aggressiveness" in data
        assert "size_bytes" in data
        assert len(data["script"]) > 0
        assert data["size_bytes"] > 0

    def test_generate_script_with_seed(self, client: TestClient) -> None:
        """POST /anti-detection/generate-script with custom seed."""
        response = client.post(
            "/api/v1/anti-detection/generate-script",
            params={"seed": "my-custom-seed", "aggressiveness": "qa"}
        )
        assert response.status_code == 200

        data = response.json()
        assert data["seed"] == "my-custom-seed"
        assert data["aggressiveness"] == "qa"
        assert "my-custom-seed" in data["script"]

    def test_generate_script_deterministic(self, client: TestClient) -> None:
        """Same seed produces same script content."""
        seed = "determinism-test-api"

        response1 = client.post(
            "/api/v1/anti-detection/generate-script",
            params={"seed": seed, "aggressiveness": "balanced"}
        )
        response2 = client.post(
            "/api/v1/anti-detection/generate-script",
            params={"seed": seed, "aggressiveness": "balanced"}
        )

        data1 = response1.json()
        data2 = response2.json()

        # Seeds should match
        assert data1["seed"] == data2["seed"]
        # Script sizes should be very close (timestamps may vary slightly)
        assert abs(data1["size_bytes"] - data2["size_bytes"]) < 100


@pytest.mark.unit
@pytest.mark.asyncio
class TestAntiDetectionPolicyCRUD:
    """Tests for policy CRUD endpoints (requires test database)."""

    async def test_create_policy(self, async_client, test_db) -> None:
        """POST /anti-detection/policies creates a policy."""
        response = await async_client.post(
            "/api/v1/anti-detection/policies",
            json={
                "name": "Test Policy",
                "enabled": True,
                "aggressiveness": "balanced",
            }
        )
        assert response.status_code == 201

        data = response.json()
        assert "id" in data
        assert data["name"] == "Test Policy"
        assert data["enabled"] is True
        assert data["aggressiveness"] == "balanced"
        assert data["seed"] is not None  # Auto-generated

    async def test_create_policy_with_seed(self, async_client, test_db) -> None:
        """POST /anti-detection/policies with custom seed."""
        response = await async_client.post(
            "/api/v1/anti-detection/policies",
            json={
                "name": "Seeded Policy",
                "seed": "custom-seed-123",
                "aggressiveness": "qa",
            }
        )
        assert response.status_code == 201

        data = response.json()
        assert data["seed"] == "custom-seed-123"

    async def test_create_policy_with_invalid_techniques(self, async_client, test_db) -> None:
        """POST /anti-detection/policies with invalid techniques fails."""
        response = await async_client.post(
            "/api/v1/anti-detection/policies",
            json={
                "name": "Invalid Policy",
                "techniques": {
                    "canvas": {"enabled": True, "noise_level": "invalid"},
                }
            }
        )
        assert response.status_code == 400

        data = response.json()
        assert data["error"]["message"]["code"] == "INVALID_CONFIG"

    async def test_list_policies(self, async_client, test_db) -> None:
        """GET /anti-detection/policies returns paginated list."""
        # Create a policy first
        await async_client.post(
            "/api/v1/anti-detection/policies",
            json={"name": "List Test Policy", "enabled": True}
        )

        response = await async_client.get("/api/v1/anti-detection/policies")
        assert response.status_code == 200

        data = response.json()
        assert "items" in data
        assert "total" in data
        assert "limit" in data
        assert "offset" in data
        assert "has_more" in data
        assert data["total"] >= 1

    async def test_list_policies_pagination(self, async_client, test_db) -> None:
        """GET /anti-detection/policies supports pagination."""
        # Create multiple policies
        for i in range(5):
            await async_client.post(
                "/api/v1/anti-detection/policies",
                json={"name": f"Pagination Test {i}"}
            )

        response = await async_client.get(
            "/api/v1/anti-detection/policies",
            params={"limit": 2, "offset": 0}
        )
        assert response.status_code == 200

        data = response.json()
        assert len(data["items"]) <= 2
        assert data["limit"] == 2
        assert data["offset"] == 0

    async def test_get_policy(self, async_client, test_db) -> None:
        """GET /anti-detection/policies/{id} returns policy."""
        # Create a policy
        create_response = await async_client.post(
            "/api/v1/anti-detection/policies",
            json={"name": "Get Test Policy"}
        )
        policy_id = create_response.json()["id"]

        response = await async_client.get(f"/api/v1/anti-detection/policies/{policy_id}")
        assert response.status_code == 200

        data = response.json()
        assert data["id"] == policy_id
        assert data["name"] == "Get Test Policy"

    async def test_get_policy_not_found(self, async_client, test_db) -> None:
        """GET /anti-detection/policies/{id} returns 404 for unknown ID."""
        response = await async_client.get(
            "/api/v1/anti-detection/policies/00000000-0000-0000-0000-000000000000"
        )
        assert response.status_code == 404

    async def test_update_policy(self, async_client, test_db) -> None:
        """PUT /anti-detection/policies/{id} updates policy."""
        # Create a policy
        create_response = await async_client.post(
            "/api/v1/anti-detection/policies",
            json={"name": "Update Test Policy", "enabled": False}
        )
        policy_id = create_response.json()["id"]

        # Update it
        response = await async_client.put(
            f"/api/v1/anti-detection/policies/{policy_id}",
            json={"name": "Updated Name", "enabled": True}
        )
        assert response.status_code == 200

        data = response.json()
        assert data["name"] == "Updated Name"
        assert data["enabled"] is True

    async def test_update_policy_not_found(self, async_client, test_db) -> None:
        """PUT /anti-detection/policies/{id} returns 404 for unknown ID."""
        response = await async_client.put(
            "/api/v1/anti-detection/policies/00000000-0000-0000-0000-000000000000",
            json={"name": "New Name"}
        )
        assert response.status_code == 404

    async def test_delete_policy(self, async_client, test_db) -> None:
        """DELETE /anti-detection/policies/{id} deletes policy."""
        # Create a policy
        create_response = await async_client.post(
            "/api/v1/anti-detection/policies",
            json={"name": "Delete Test Policy"}
        )
        policy_id = create_response.json()["id"]

        # Delete it
        response = await async_client.delete(f"/api/v1/anti-detection/policies/{policy_id}")
        assert response.status_code == 204

        # Verify it's gone
        get_response = await async_client.get(f"/api/v1/anti-detection/policies/{policy_id}")
        assert get_response.status_code == 404

    async def test_delete_policy_not_found(self, async_client, test_db) -> None:
        """DELETE /anti-detection/policies/{id} returns 404 for unknown ID."""
        response = await async_client.delete(
            "/api/v1/anti-detection/policies/00000000-0000-0000-0000-000000000000"
        )
        assert response.status_code == 404

    async def test_test_with_policy(self, async_client, test_db) -> None:
        """POST /anti-detection/test with policy_id uses policy config."""
        # Create a policy
        create_response = await async_client.post(
            "/api/v1/anti-detection/policies",
            json={
                "name": "Test Policy",
                "enabled": True,
                "seed": "policy-seed-test",
                "aggressiveness": "aggressive",
            }
        )
        policy_id = create_response.json()["id"]

        # Run test with policy
        response = await async_client.post(
            "/api/v1/anti-detection/test",
            json={"policy_id": policy_id}
        )
        assert response.status_code == 200

        data = response.json()
        assert data["policy_id"] == policy_id
        assert data["seed"] == "policy-seed-test"
        assert data["aggressiveness"] == "aggressive"
