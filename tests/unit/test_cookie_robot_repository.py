"""
Unit Tests for Cookie Robot Repositories

Tests for CookieRobotSiteRepository and CookieRobotRunRepository.
"""

import pytest
import pytest_asyncio
from pathlib import Path


@pytest.mark.unit
class TestCookieRobotSiteRepository:
    """Tests for CookieRobotSiteRepository."""

    @pytest_asyncio.fixture
    async def repository(self, test_db: Path):
        """Get the repository after migrations are applied."""
        from src.db.cookie_robot_repository import CookieRobotSiteRepository
        return CookieRobotSiteRepository

    @pytest.mark.asyncio
    async def test_create_site(self, repository):
        """Should create a new warming site."""
        site = await repository.create(
            url="https://www.test-unique-site.com",
            name="Test Site",
            category="test",
            warm_duration_seconds=30,
            scroll_behavior="medium",
        )

        assert site is not None
        assert site.id is not None
        assert site.url == "https://www.test-unique-site.com"
        assert site.name == "Test Site"
        assert site.category == "test"
        assert site.warm_duration_seconds == 30
        assert site.scroll_behavior == "medium"
        assert site.enabled is True
        assert site.is_default is False

    @pytest.mark.asyncio
    async def test_create_site_with_actions(self, repository):
        """Should create a site with custom actions."""
        actions = [
            {"type": "click", "selector": "#cookie-accept"},
            {"type": "wait", "duration": 1000},
            {"type": "scroll", "amount": 500},
        ]
        click_elements = ["button.accept", "a.dismiss"]

        site = await repository.create(
            url="https://example.com",
            name="Example",
            actions=actions,
            click_elements=click_elements,
        )

        assert site.actions == actions
        assert site.click_elements == click_elements

    @pytest.mark.asyncio
    async def test_get_by_id(self, repository):
        """Should retrieve a site by ID."""
        created = await repository.create(
            url="https://youtube.com",
            name="YouTube",
            category="video",
        )

        retrieved = await repository.get_by_id(created.id)

        assert retrieved is not None
        assert retrieved.id == created.id
        assert retrieved.url == "https://youtube.com"
        assert retrieved.name == "YouTube"

    @pytest.mark.asyncio
    async def test_get_by_id_not_found(self, repository):
        """Should return None for non-existent ID."""
        result = await repository.get_by_id("non-existent-id")
        assert result is None

    @pytest.mark.asyncio
    async def test_get_all(self, repository):
        """Should retrieve all sites."""
        await repository.create(url="https://site1.com", name="Site 1")
        await repository.create(url="https://site2.com", name="Site 2")

        sites = await repository.get_all()

        assert len(sites) >= 2

    @pytest.mark.asyncio
    async def test_get_all_enabled_only(self, repository):
        """Should filter to only enabled sites."""
        await repository.create(url="https://enabled.com", name="Enabled", enabled=True)
        disabled_site = await repository.create(
            url="https://disabled.com", name="Disabled", enabled=True
        )
        await repository.update(disabled_site.id, enabled=False)

        enabled_sites = await repository.get_all(enabled_only=True)

        for site in enabled_sites:
            assert site.enabled is True

    @pytest.mark.asyncio
    async def test_get_all_by_category(self, repository):
        """Should filter by category."""
        await repository.create(url="https://google.com", name="Google", category="search")
        await repository.create(url="https://facebook.com", name="Facebook", category="social")

        search_sites = await repository.get_all(category="search")

        for site in search_sites:
            assert site.category == "search"

    @pytest.mark.asyncio
    async def test_update_site(self, repository):
        """Should update site properties."""
        site = await repository.create(
            url="https://example.com",
            name="Example",
            warm_duration_seconds=30,
        )

        updated = await repository.update(
            site.id,
            name="Updated Example",
            warm_duration_seconds=60,
            scroll_behavior="heavy",
        )

        assert updated is not None
        assert updated.name == "Updated Example"
        assert updated.warm_duration_seconds == 60
        assert updated.scroll_behavior == "heavy"

    @pytest.mark.asyncio
    async def test_update_site_not_found(self, repository):
        """Should return None for non-existent site."""
        result = await repository.update("non-existent-id", name="New Name")
        assert result is None

    @pytest.mark.asyncio
    async def test_delete_site(self, repository):
        """Should delete a site."""
        site = await repository.create(url="https://delete-me.com", name="Delete Me")

        deleted = await repository.delete(site.id)

        assert deleted is True
        retrieved = await repository.get_by_id(site.id)
        assert retrieved is None

    @pytest.mark.asyncio
    async def test_delete_site_not_found(self, repository):
        """Should return False for non-existent site."""
        deleted = await repository.delete("non-existent-id")
        assert deleted is False


@pytest.mark.unit
class TestCookieRobotRunRepository:
    """Tests for CookieRobotRunRepository."""

    @pytest_asyncio.fixture
    async def repository(self, test_db: Path):
        """Get the repository after migrations are applied."""
        from src.db.cookie_robot_repository import CookieRobotRunRepository
        return CookieRobotRunRepository

    @pytest.mark.asyncio
    async def test_create_run(self, repository, test_profile):
        """Should create a new warming run."""
        run = await repository.create(
            profile_id=test_profile["id"],
            sites_total=5,
        )

        assert run is not None
        assert run.id is not None
        assert run.profile_id == test_profile["id"]
        assert run.status == "pending"
        assert run.sites_total == 5
        assert run.sites_visited == 0
        assert run.sites_failed == 0
        assert run.cookies_collected == 0

    @pytest.mark.asyncio
    async def test_get_by_id(self, repository, test_profile):
        """Should retrieve a run by ID."""
        created = await repository.create(profile_id=test_profile["id"], sites_total=3)

        retrieved = await repository.get_by_id(created.id)

        assert retrieved is not None
        assert retrieved.id == created.id
        assert retrieved.profile_id == test_profile["id"]

    @pytest.mark.asyncio
    async def test_get_by_id_not_found(self, repository, test_profile):
        """Should return None for non-existent ID."""
        result = await repository.get_by_id("non-existent-id")
        assert result is None

    @pytest.mark.asyncio
    async def test_get_by_profile(self, repository, test_profile):
        """Should get runs for a specific profile."""
        profile_id = test_profile["id"]

        await repository.create(profile_id=profile_id, sites_total=3)
        await repository.create(profile_id=profile_id, sites_total=5)

        runs = await repository.get_by_profile(profile_id)

        assert len(runs) == 2
        for run in runs:
            assert run.profile_id == profile_id

    @pytest.mark.asyncio
    async def test_update_status_to_running(self, repository, test_profile):
        """Should update status to running and set started_at."""
        run = await repository.create(profile_id=test_profile["id"], sites_total=3)

        success = await repository.update_status(run.id, "running")

        assert success is True
        updated = await repository.get_by_id(run.id)
        assert updated.status == "running"
        assert updated.started_at is not None

    @pytest.mark.asyncio
    async def test_update_status_to_completed(self, repository, test_profile):
        """Should update status to completed and set completed_at."""
        run = await repository.create(profile_id=test_profile["id"], sites_total=3)
        await repository.update_status(run.id, "running")

        success = await repository.update_status(run.id, "completed")

        assert success is True
        updated = await repository.get_by_id(run.id)
        assert updated.status == "completed"
        assert updated.completed_at is not None
        assert updated.duration_seconds is not None

    @pytest.mark.asyncio
    async def test_update_status_to_failed(self, repository, test_profile):
        """Should update status to failed with error message."""
        run = await repository.create(profile_id=test_profile["id"], sites_total=3)
        await repository.update_status(run.id, "running")

        success = await repository.update_status(
            run.id, "failed", error_message="Connection timeout"
        )

        assert success is True
        updated = await repository.get_by_id(run.id)
        assert updated.status == "failed"
        assert updated.error_message == "Connection timeout"

    @pytest.mark.asyncio
    async def test_update_progress(self, repository, test_profile):
        """Should update run progress counters."""
        run = await repository.create(profile_id=test_profile["id"], sites_total=5)
        await repository.update_status(run.id, "running")

        success = await repository.update_progress(
            run.id,
            sites_visited=3,
            sites_failed=1,
            cookies_collected=25,
            localstorage_items=10,
        )

        assert success is True
        updated = await repository.get_by_id(run.id)
        assert updated.sites_visited == 3
        assert updated.sites_failed == 1
        assert updated.cookies_collected == 25
        assert updated.localstorage_items == 10

    @pytest.mark.asyncio
    async def test_append_log(self, repository, test_profile):
        """Should append log entries."""
        run = await repository.create(profile_id=test_profile["id"], sites_total=3)

        entry1 = {"timestamp": 1234567890, "action": "visit", "url": "https://google.com"}
        entry2 = {"timestamp": 1234567900, "action": "scroll", "amount": 500}

        await repository.append_log(run.id, entry1)
        await repository.append_log(run.id, entry2)

        updated = await repository.get_by_id(run.id)
        assert updated.log is not None
        assert len(updated.log) == 2
        assert updated.log[0]["action"] == "visit"
        assert updated.log[1]["action"] == "scroll"

    @pytest.mark.asyncio
    async def test_get_active_run(self, repository, test_profile):
        """Should get active run for a profile."""
        profile_id = test_profile["id"]

        # Create a completed run
        completed_run = await repository.create(profile_id=profile_id, sites_total=3)
        await repository.update_status(completed_run.id, "running")
        await repository.update_status(completed_run.id, "completed")

        # Create an active run
        active_run = await repository.create(profile_id=profile_id, sites_total=5)
        await repository.update_status(active_run.id, "running")

        result = await repository.get_active_run(profile_id)

        assert result is not None
        assert result.id == active_run.id
        assert result.status == "running"

    @pytest.mark.asyncio
    async def test_get_active_run_none(self, repository, test_profile):
        """Should return None when no active run exists."""
        profile_id = test_profile["id"]

        # Create only completed runs
        run = await repository.create(profile_id=profile_id, sites_total=3)
        await repository.update_status(run.id, "running")
        await repository.update_status(run.id, "completed")

        result = await repository.get_active_run(profile_id)

        assert result is None

    @pytest.mark.asyncio
    async def test_get_by_profile_with_limit(self, repository, test_profile):
        """Should respect limit parameter."""
        profile_id = test_profile["id"]

        for i in range(5):
            await repository.create(profile_id=profile_id, sites_total=i + 1)

        runs = await repository.get_by_profile(profile_id, limit=3)

        assert len(runs) == 3
