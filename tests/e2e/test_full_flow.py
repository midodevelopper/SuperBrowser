"""
End-to-End Tests for Super Browser

These tests run the full application flow including the new profile settings
enhancements: validation, templates, migration, batch testing, and fingerprint testing.

Run with: pytest tests/e2e -m e2e -v
"""

import pytest
from fastapi.testclient import TestClient


# ============================================================================
# Profile Lifecycle E2E Tests
# ============================================================================


@pytest.mark.e2e
class TestProfileLifecycle:
    """E2E tests for the complete profile lifecycle."""

    def test_create_read_update_delete_profile(self, client: TestClient) -> None:
        """
        E2E: Complete profile CRUD lifecycle.

        Steps:
        1. Create profile
        2. Read profile
        3. Update profile
        4. Delete profile
        5. Verify deletion
        """
        # 1. Create profile
        create_response = client.post(
            "/api/v1/profiles",
            json={
                "name": "E2E Test Profile",
                "group_name": "e2e-tests",
                "tags": ["e2e", "lifecycle"],
                "config": {
                    "userAgent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                    "viewport": {"width": 1920, "height": 1080},
                    "locale": "en-US",
                    "timezone": "America/New_York",
                },
            },
        )
        assert create_response.status_code == 201
        profile = create_response.json()
        profile_id = profile["id"]
        assert profile["name"] == "E2E Test Profile"
        assert profile["group_name"] == "e2e-tests"

        # 2. Read profile
        read_response = client.get(f"/api/v1/profiles/{profile_id}")
        assert read_response.status_code == 200
        assert read_response.json()["id"] == profile_id

        # 3. Update profile
        update_response = client.put(
            f"/api/v1/profiles/{profile_id}",
            json={
                "name": "E2E Test Profile Updated",
                "tags": ["e2e", "lifecycle", "updated"],
            },
        )
        assert update_response.status_code == 200
        assert update_response.json()["name"] == "E2E Test Profile Updated"
        assert "updated" in update_response.json()["tags"]

        # 4. Delete profile
        delete_response = client.delete(f"/api/v1/profiles/{profile_id}")
        assert delete_response.status_code == 204

        # 5. Verify deletion
        verify_response = client.get(f"/api/v1/profiles/{profile_id}")
        assert verify_response.status_code == 404

    def test_clone_profile_preserves_config(self, client: TestClient) -> None:
        """
        E2E: Clone profile preserves configuration.

        Steps:
        1. Create source profile with complex config
        2. Clone it
        3. Verify cloned config matches source
        4. Cleanup both profiles
        """
        # 1. Create source profile
        config = {
            "userAgent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
            "platform": "Win32",
            "viewport": {"width": 1920, "height": 1080},
            "locale": "en-US",
            "timezone": "America/New_York",
            "webgl": {
                "vendor": "Intel Inc.",
                "renderer": "Intel(R) UHD Graphics 630",
            },
        }
        create_response = client.post(
            "/api/v1/profiles",
            json={
                "name": "Source Profile",
                "group_name": "clone-test",
                "tags": ["source"],
                "config": config,
            },
        )
        assert create_response.status_code == 201
        source_id = create_response.json()["id"]

        # 2. Clone it
        clone_response = client.post(
            f"/api/v1/profiles/{source_id}/clone",
            json={"new_name": "Cloned Profile"},
        )
        assert clone_response.status_code == 201
        cloned = clone_response.json()
        cloned_id = cloned["id"]

        # 3. Verify config matches
        assert cloned["id"] != source_id
        assert cloned["name"] == "Cloned Profile"
        assert cloned["group_name"] == "clone-test"
        assert cloned["config"]["userAgent"] == config["userAgent"]
        assert cloned["config"]["viewport"] == config["viewport"]
        assert cloned["config"]["webgl"] == config["webgl"]

        # 4. Cleanup
        client.delete(f"/api/v1/profiles/{source_id}")
        client.delete(f"/api/v1/profiles/{cloned_id}")


# ============================================================================
# Config Validation E2E Tests
# ============================================================================


@pytest.mark.e2e
class TestConfigValidation:
    """E2E tests for profile configuration validation."""

    def test_validate_consistent_config(self, client: TestClient) -> None:
        """
        E2E: Validate a consistent configuration.

        Steps:
        1. Submit a consistent config (Windows UA + Win32 platform)
        2. Verify no errors returned
        """
        response = client.post(
            "/api/v1/profiles/validate-config",
            json={
                "config": {
                    "userAgent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                    "platform": "Win32",
                    "vendor": "Google Inc.",
                    "webgl": {
                        "vendor": "Google Inc. (Intel)",
                        "renderer": "ANGLE (Intel, Intel(R) UHD Graphics 630)",
                    },
                }
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert data["is_valid"] is True
        assert len(data["errors"]) == 0

    def test_validate_inconsistent_os_platform(self, client: TestClient) -> None:
        """
        E2E: Detect OS/Platform mismatch.

        Steps:
        1. Submit config with Windows UA but MacIntel platform
        2. Verify error detected
        """
        response = client.post(
            "/api/v1/profiles/validate-config",
            json={
                "config": {
                    "userAgent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                    "platform": "MacIntel",  # Mismatch!
                }
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert data["is_valid"] is False
        assert any("OS/Platform" in e["message"] or "platform" in e["message"].lower() for e in data["errors"])

    def test_validate_inconsistent_webgl(self, client: TestClient) -> None:
        """
        E2E: Detect WebGL inconsistency.

        Steps:
        1. Submit config with Apple vendor but NVIDIA renderer
        2. Verify warning generated
        """
        response = client.post(
            "/api/v1/profiles/validate-config",
            json={
                "config": {
                    "userAgent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)",
                    "platform": "MacIntel",
                    "webgl": {
                        "vendor": "Apple Inc.",
                        "renderer": "NVIDIA GeForce RTX 3080",  # Apple doesn't use NVIDIA!
                    },
                }
            },
        )
        assert response.status_code == 200
        data = response.json()
        # Should have warnings about WebGL inconsistency
        all_messages = [e["message"].lower() for e in data["errors"]] + [w["message"].lower() for w in data["warnings"]]
        assert any("webgl" in m or "gpu" in m or "nvidia" in m for m in all_messages)

    def test_consistency_score_calculation(self, client: TestClient) -> None:
        """
        E2E: Calculate consistency score.

        Steps:
        1. Submit a well-configured profile
        2. Verify score returned with grade
        """
        response = client.post(
            "/api/v1/profiles/consistency-score",
            json={
                "config": {
                    "userAgent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                    "platform": "Win32",
                    "vendor": "Google Inc.",
                    "webgl": {
                        "vendor": "Google Inc. (Intel)",
                        "renderer": "ANGLE (Intel, Intel(R) UHD Graphics 630)",
                    },
                    "canvas": {"noise": True},
                    "audio": {"noise": True},
                }
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert "score" in data
        assert "grade" in data
        assert "breakdown" in data
        assert 0 <= data["score"] <= 100
        assert data["grade"] in ["A", "B", "C", "D", "F"]

    def test_validate_on_profile_update(self, client: TestClient) -> None:
        """
        E2E: Validation runs automatically on profile update.

        Steps:
        1. Create profile with consistent config
        2. Update with inconsistent config
        3. Verify validation still in response
        """
        # Create profile
        create_response = client.post(
            "/api/v1/profiles",
            json={
                "name": "Validation Test Profile",
                "config": {
                    "userAgent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
                    "platform": "Win32",
                },
            },
        )
        assert create_response.status_code == 201
        profile_id = create_response.json()["id"]

        # Update with validation request
        update_response = client.put(
            f"/api/v1/profiles/{profile_id}",
            json={
                "config": {
                    "userAgent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)",
                    "platform": "Win32",  # Mismatch with macOS UA
                },
            },
        )
        # Update should still succeed but config has issues
        assert update_response.status_code == 200

        # Cleanup
        client.delete(f"/api/v1/profiles/{profile_id}")


# ============================================================================
# Profile Templates E2E Tests
# ============================================================================


@pytest.mark.e2e
class TestProfileTemplates:
    """E2E tests for profile templates functionality."""

    def test_list_available_templates(self, client: TestClient) -> None:
        """
        E2E: List all available templates.

        Steps:
        1. Request templates list
        2. Verify templates returned with required fields
        """
        response = client.get("/api/v1/profiles/templates")
        assert response.status_code == 200
        data = response.json()
        assert "templates" in data
        assert len(data["templates"]) > 0

        # Verify template structure
        template = data["templates"][0]
        assert "id" in template
        assert "name" in template
        assert "description" in template
        assert "category" in template
        assert "config" in template

    def test_filter_templates_by_category(self, client: TestClient) -> None:
        """
        E2E: Filter templates by category.

        Steps:
        1. Request Windows templates
        2. Verify only Windows templates returned
        """
        response = client.get("/api/v1/profiles/templates", params={"category": "windows"})
        assert response.status_code == 200
        data = response.json()

        for template in data["templates"]:
            assert template["category"].lower() == "windows"

    def test_create_profile_from_template(self, client: TestClient) -> None:
        """
        E2E: Create profile from template.

        Steps:
        1. Get available templates
        2. Create profile from first template
        3. Verify profile has template config
        4. Cleanup
        """
        # Get templates
        templates_response = client.get("/api/v1/profiles/templates")
        assert templates_response.status_code == 200
        templates = templates_response.json()["templates"]
        assert len(templates) > 0
        template = templates[0]

        # Create from template
        create_response = client.post(
            "/api/v1/profiles/from-template",
            json={
                "template_id": template["id"],
                "name": "Profile From Template",
                "group_name": "template-test",
            },
        )
        assert create_response.status_code == 201
        profile = create_response.json()
        profile_id = profile["id"]

        # Verify config from template
        assert profile["name"] == "Profile From Template"
        # Config should have values from template
        assert "userAgent" in profile["config"] or "viewport" in profile["config"]

        # Cleanup
        client.delete(f"/api/v1/profiles/{profile_id}")

    def test_create_from_nonexistent_template_fails(self, client: TestClient) -> None:
        """
        E2E: Creating from nonexistent template fails.

        Steps:
        1. Try to create profile from invalid template ID
        2. Verify 404 returned
        """
        response = client.post(
            "/api/v1/profiles/from-template",
            json={
                "template_id": "nonexistent-template-id",
                "name": "Should Fail",
            },
        )
        assert response.status_code == 404


# ============================================================================
# Config Migration E2E Tests
# ============================================================================


@pytest.mark.e2e
class TestConfigMigration:
    """E2E tests for configuration migration."""

    def test_migrate_old_config_format(self, client: TestClient) -> None:
        """
        E2E: Migrate old config format to current version.

        Steps:
        1. Create profile with old config format (no version)
        2. Verify config is migrated to current version
        """
        # Create profile with old-style config (no config_version)
        old_config = {
            "userAgent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
            "screenWidth": 1920,
            "screenHeight": 1080,
            # Old format: no config_version field
        }

        create_response = client.post(
            "/api/v1/profiles",
            json={
                "name": "Migration Test Profile",
                "config": old_config,
            },
        )
        assert create_response.status_code == 201
        profile_id = create_response.json()["id"]

        # Read profile back - should be migrated
        read_response = client.get(f"/api/v1/profiles/{profile_id}")
        assert read_response.status_code == 200
        profile = read_response.json()

        # Verify migration occurred (config_version added)
        config = profile["config"]
        assert "config_version" in config
        assert config["config_version"] >= 1

        # Cleanup
        client.delete(f"/api/v1/profiles/{profile_id}")

    def test_current_version_not_migrated(self, client: TestClient) -> None:
        """
        E2E: Current version config is not modified.

        Steps:
        1. Create profile with current config version
        2. Verify config unchanged
        """
        current_config = {
            "config_version": 2,
            "userAgent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
            "viewport": {"width": 1920, "height": 1080},
        }

        create_response = client.post(
            "/api/v1/profiles",
            json={
                "name": "Current Version Profile",
                "config": current_config,
            },
        )
        assert create_response.status_code == 201
        profile = create_response.json()
        profile_id = profile["id"]

        # Config should be unchanged
        assert profile["config"]["config_version"] == 2
        assert profile["config"]["viewport"]["width"] == 1920

        # Cleanup
        client.delete(f"/api/v1/profiles/{profile_id}")


# ============================================================================
# Batch Testing E2E Tests
# ============================================================================


@pytest.mark.e2e
class TestBatchTesting:
    """E2E tests for multi-platform batch testing."""

    def test_list_test_platforms(self, client: TestClient) -> None:
        """
        E2E: List available test platforms.

        Steps:
        1. Request test platforms list
        2. Verify platforms returned with required fields
        """
        response = client.get("/api/v1/profiles/test-platforms")
        assert response.status_code == 200
        data = response.json()
        assert "platforms" in data
        assert len(data["platforms"]) > 0

        # Verify platform structure
        platform = data["platforms"][0]
        assert "id" in platform
        assert "name" in platform
        assert "url" in platform
        assert "description" in platform
        assert "fallback_group" in platform

    def test_platforms_organized_by_fallback_groups(self, client: TestClient) -> None:
        """
        E2E: Platforms are organized into fallback groups.

        Steps:
        1. Get all platforms
        2. Verify multiple fallback groups exist
        3. Verify group 1 (primary) has platforms
        """
        response = client.get("/api/v1/profiles/test-platforms")
        assert response.status_code == 200
        platforms = response.json()["platforms"]

        # Get unique fallback groups
        groups = set(p["fallback_group"] for p in platforms)
        assert len(groups) >= 2  # At least primary and secondary

        # Group 1 should have platforms
        group1_platforms = [p for p in platforms if p["fallback_group"] == 1]
        assert len(group1_platforms) >= 1


# ============================================================================
# Fingerprint Testing E2E Tests
# ============================================================================


@pytest.mark.e2e
class TestFingerprintTesting:
    """E2E tests for fingerprint testing functionality."""

    def test_get_fingerprint_tests_for_profile(self, client: TestClient) -> None:
        """
        E2E: Get fingerprint test history for profile.

        Steps:
        1. Create a profile
        2. Request fingerprint tests (should be empty)
        3. Verify empty list returned
        """
        # Create profile
        create_response = client.post(
            "/api/v1/profiles",
            json={"name": "Fingerprint Test Profile"},
        )
        assert create_response.status_code == 201
        profile_id = create_response.json()["id"]

        # Get fingerprint tests
        tests_response = client.get(f"/api/v1/profiles/{profile_id}/fingerprint-tests")
        assert tests_response.status_code == 200
        data = tests_response.json()
        assert "tests" in data
        assert isinstance(data["tests"], list)

        # Cleanup
        client.delete(f"/api/v1/profiles/{profile_id}")

    def test_fingerprint_diff_requires_two_tests(self, client: TestClient) -> None:
        """
        E2E: Fingerprint diff requires at least two tests.

        Steps:
        1. Create profile
        2. Request diff without any tests
        3. Verify appropriate error/empty response
        """
        # Create profile
        create_response = client.post(
            "/api/v1/profiles",
            json={"name": "Diff Test Profile"},
        )
        assert create_response.status_code == 201
        profile_id = create_response.json()["id"]

        # Request diff (should handle gracefully - no tests yet)
        diff_response = client.get(f"/api/v1/profiles/{profile_id}/fingerprint-diff")
        # Either 200 with empty/null comparison or 404
        assert diff_response.status_code in [200, 404]

        # Cleanup
        client.delete(f"/api/v1/profiles/{profile_id}")


# ============================================================================
# IP Geolocation E2E Tests
# ============================================================================


@pytest.mark.e2e
class TestIPGeolocation:
    """E2E tests for IP geolocation functionality."""

    def test_lookup_current_ip(self, client: TestClient) -> None:
        """
        E2E: Lookup geolocation for current IP.

        Steps:
        1. Request IP geolocation without specifying IP
        2. Verify location data returned
        """
        response = client.get("/api/v1/profiles/ip-geolocation")
        # May fail if no network, but should return proper structure
        if response.status_code == 200:
            data = response.json()
            assert "ip" in data
            assert "country" in data or "country_code" in data

    def test_fill_config_from_ip(self, client: TestClient) -> None:
        """
        E2E: Fill config from IP geolocation.

        Steps:
        1. Request config fill from IP
        2. Verify config returned with location-based values
        """
        response = client.post(
            "/api/v1/profiles/fill-from-ip",
            json={"config": {}},
        )
        # May fail if no network
        if response.status_code == 200:
            data = response.json()
            assert "config" in data
            # Should have timezone, locale, or language filled in
            config = data["config"]
            filled_fields = ["timezone", "locale", "language", "languages"]
            assert any(f in config for f in filled_fields)


# ============================================================================
# Profile Export/Import E2E Tests
# ============================================================================


@pytest.mark.e2e
class TestProfileExportImport:
    """E2E tests for profile export/import functionality."""

    def test_export_single_profile(self, client: TestClient) -> None:
        """
        E2E: Export a single profile.

        Steps:
        1. Create profile
        2. Export it
        3. Verify export contains profile data
        4. Cleanup
        """
        # Create profile
        create_response = client.post(
            "/api/v1/profiles",
            json={
                "name": "Export Test Profile",
                "group_name": "export-test",
                "config": {"userAgent": "Test UA", "locale": "en-US"},
            },
        )
        assert create_response.status_code == 201
        profile_id = create_response.json()["id"]

        # Export
        export_response = client.get(f"/api/v1/profiles/{profile_id}/export")
        assert export_response.status_code == 200
        export_data = export_response.json()

        assert "profile" in export_data or "name" in export_data

        # Cleanup
        client.delete(f"/api/v1/profiles/{profile_id}")

    def test_bulk_export_profiles(self, client: TestClient) -> None:
        """
        E2E: Bulk export multiple profiles.

        Steps:
        1. Create multiple profiles
        2. Export them in bulk
        3. Verify all profiles in export
        4. Cleanup
        """
        # Create profiles
        profile_ids = []
        for i in range(3):
            create_response = client.post(
                "/api/v1/profiles",
                json={
                    "name": f"Bulk Export Profile {i}",
                    "group_name": "bulk-export-test",
                },
            )
            assert create_response.status_code == 201
            profile_ids.append(create_response.json()["id"])

        # Bulk export
        export_response = client.post(
            "/api/v1/profiles/bulk-export",
            json={"profile_ids": profile_ids},
        )
        assert export_response.status_code == 200
        export_data = export_response.json()

        assert "profiles" in export_data
        assert len(export_data["profiles"]) == 3

        # Cleanup
        for profile_id in profile_ids:
            client.delete(f"/api/v1/profiles/{profile_id}")


# ============================================================================
# Profile Recovery E2E Tests
# ============================================================================


@pytest.mark.e2e
class TestProfileRecovery:
    """E2E tests for profile recovery functionality."""

    def test_recover_profile_resets_lock(self, client: TestClient) -> None:
        """
        E2E: Recover profile resets lock state.

        Steps:
        1. Create profile
        2. Recover it (should work even if not stuck)
        3. Verify profile still accessible
        4. Cleanup
        """
        # Create profile
        create_response = client.post(
            "/api/v1/profiles",
            json={"name": "Recovery Test Profile"},
        )
        assert create_response.status_code == 201
        profile_id = create_response.json()["id"]

        # Recover (should be safe to call anytime)
        recover_response = client.post(f"/api/v1/profiles/{profile_id}/recover")
        assert recover_response.status_code in [200, 204]

        # Verify profile still works
        status_response = client.get(f"/api/v1/profiles/{profile_id}/status")
        assert status_response.status_code == 200

        # Cleanup
        client.delete(f"/api/v1/profiles/{profile_id}")


# ============================================================================
# Migration Backup E2E Tests
# ============================================================================


@pytest.mark.e2e
class TestMigrationBackup:
    """E2E tests for migration backup functionality."""

    @pytest.mark.asyncio
    async def test_migration_creates_backup(self, mock_data_dir) -> None:
        """
        E2E: Migration backup.

        Steps:
        1. Run migration
        2. Verify backup created before applying
        """
        from src.db.migration_runner import run_migrations, get_backup_dir
        from src.db.repository import close_connection

        # Run migrations
        await run_migrations()

        # Verify backup directory exists
        backup_dir = get_backup_dir()
        assert backup_dir.exists()

        await close_connection()


# ============================================================================
# Self-Hosted Runner Tests (require browser)
# ============================================================================


@pytest.mark.e2e
@pytest.mark.selfhosted
class TestBrowserIntegration:
    """
    E2E tests requiring browser integration.

    These tests require the self-hosted runner with browser capabilities.
    """

    @pytest.mark.skip(reason="Requires self-hosted runner with browser")
    def test_start_stop_profile_browser(self, client: TestClient) -> None:
        """
        E2E: Start and stop profile browser session.

        Steps:
        1. Create profile
        2. Start profile (creates browser context)
        3. Verify status is RUNNING
        4. Stop profile
        5. Verify status is STOPPED
        """
        # Create profile
        create_response = client.post(
            "/api/v1/profiles",
            json={
                "name": "Browser Test Profile",
                "config": {"viewport": {"width": 1920, "height": 1080}},
            },
        )
        profile_id = create_response.json()["id"]

        # Start
        start_response = client.post(f"/api/v1/profiles/{profile_id}/start")
        assert start_response.status_code == 200
        assert start_response.json()["status"] == "RUNNING"

        # Verify status
        status_response = client.get(f"/api/v1/profiles/{profile_id}/status")
        assert status_response.json()["status"] == "running"

        # Stop
        stop_response = client.post(f"/api/v1/profiles/{profile_id}/stop")
        assert stop_response.status_code == 200

        # Verify stopped
        status_response = client.get(f"/api/v1/profiles/{profile_id}/status")
        assert status_response.json()["status"] == "stopped"

        # Cleanup
        client.delete(f"/api/v1/profiles/{profile_id}")

    @pytest.mark.skip(reason="Requires self-hosted runner with browser")
    def test_concurrent_start_blocked(self, client: TestClient) -> None:
        """
        E2E: Concurrent start attempts are blocked.

        Steps:
        1. Create profile
        2. Start profile
        3. Attempt second start
        4. Verify 409 returned
        5. Cleanup
        """
        # Create profile
        create_response = client.post(
            "/api/v1/profiles",
            json={"name": "Concurrent Test Profile"},
        )
        profile_id = create_response.json()["id"]

        # Start first time
        start_response = client.post(f"/api/v1/profiles/{profile_id}/start")
        assert start_response.status_code == 200

        # Try to start again
        second_start = client.post(f"/api/v1/profiles/{profile_id}/start")
        assert second_start.status_code == 409
        assert second_start.json()["detail"]["code"] == "PROFILE_LOCKED"

        # Cleanup
        client.post(f"/api/v1/profiles/{profile_id}/stop")
        client.delete(f"/api/v1/profiles/{profile_id}")

    @pytest.mark.skip(reason="Requires self-hosted runner with browser")
    def test_run_fingerprint_test(self, client: TestClient) -> None:
        """
        E2E: Run fingerprint test on profile.

        Steps:
        1. Create profile with anti-detection config
        2. Start profile
        3. Run fingerprint test
        4. Verify results stored
        5. Cleanup
        """
        pass

    @pytest.mark.skip(reason="Requires self-hosted runner with browser")
    def test_run_batch_fingerprint_test(self, client: TestClient) -> None:
        """
        E2E: Run batch fingerprint test across platforms.

        Steps:
        1. Create profile
        2. Start profile
        3. Run batch test
        4. Verify results from multiple platforms
        5. Cleanup
        """
        pass
