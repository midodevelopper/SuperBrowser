"""
Unit Tests for Health Endpoints

Tests the /api/v1/health endpoint functionality.
"""

import pytest
from fastapi.testclient import TestClient


@pytest.mark.unit
class TestHealthEndpoint:
    """Tests for the health check endpoint."""

    def test_health_returns_200(self, client: TestClient) -> None:
        """Health endpoint should return 200 OK."""
        response = client.get("/api/v1/health")
        assert response.status_code == 200

    def test_health_returns_status(self, client: TestClient) -> None:
        """Health response should include status field."""
        response = client.get("/api/v1/health")
        data = response.json()

        assert "status" in data
        assert data["status"] in ["healthy", "degraded", "unhealthy"]

    def test_health_returns_version(self, client: TestClient) -> None:
        """Health response should include version field."""
        response = client.get("/api/v1/health")
        data = response.json()

        assert "version" in data
        assert data["version"] == "0.1.0"

    def test_health_returns_timestamp(self, client: TestClient) -> None:
        """Health response should include timestamp field."""
        response = client.get("/api/v1/health")
        data = response.json()

        assert "timestamp" in data
        assert isinstance(data["timestamp"], int)
        assert data["timestamp"] > 0

    def test_health_returns_component_status(self, client: TestClient) -> None:
        """Health response should include component status fields."""
        response = client.get("/api/v1/health")
        data = response.json()

        assert "database" in data
        assert "native_shim" in data
        assert "os_helper" in data


@pytest.mark.unit
class TestDetailedHealthEndpoint:
    """Tests for the detailed health check endpoint."""

    def test_detailed_health_returns_200(self, client: TestClient) -> None:
        """Detailed health endpoint should return 200 OK."""
        response = client.get("/api/v1/health/detailed")
        assert response.status_code == 200

    def test_detailed_health_returns_components(self, client: TestClient) -> None:
        """Detailed health response should include components list."""
        response = client.get("/api/v1/health/detailed")
        data = response.json()

        assert "components" in data
        assert isinstance(data["components"], list)
        assert len(data["components"]) > 0

    def test_detailed_health_component_structure(self, client: TestClient) -> None:
        """Each component should have name, status, and optional details."""
        response = client.get("/api/v1/health/detailed")
        data = response.json()

        for component in data["components"]:
            assert "name" in component
            assert "status" in component
            # details is optional but should be dict if present
            if "details" in component:
                assert isinstance(component["details"], dict)
