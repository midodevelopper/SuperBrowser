"""
Unit Tests for Synchronizer Repository

Tests for SynchronizerRepository database operations.
"""

import pytest
import pytest_asyncio
from pathlib import Path


@pytest.mark.unit
class TestSynchronizerRepository:
    """Tests for SynchronizerRepository."""

    @pytest_asyncio.fixture
    async def repository(self, test_db: Path):
        """Get the repository after migrations are applied."""
        from src.db.synchronizer_repository import SynchronizerRepository
        return SynchronizerRepository

    @pytest_asyncio.fixture
    async def test_profiles(self, test_db: Path):
        """Create test profiles for sync tests (master + followers)."""
        from src.db.profile_repository import ProfileRepository

        profiles = []
        for i in range(4):  # 1 master + 3 followers
            profile = await ProfileRepository.create(
                name=f"Sync Test Profile {i}",
                group_name="sync-test",
                tags=["test"],
                config={},
            )
            profiles.append({"id": profile.id, "name": profile.name})

        yield profiles

        # Cleanup
        for p in profiles:
            try:
                await ProfileRepository.delete(p["id"])
            except Exception:
                pass

    @pytest.mark.asyncio
    async def test_create_session(self, repository, test_profiles):
        """Should create a new synchronizer session."""
        master = test_profiles[0]
        followers = [test_profiles[1]["id"], test_profiles[2]["id"]]

        session = await repository.create(
            name="Test Session",
            master_profile_id=master["id"],
            follower_profile_ids=followers,
        )

        assert session is not None
        assert session.id is not None
        assert session.name == "Test Session"
        assert session.master_profile_id == master["id"]
        assert session.follower_profile_ids == followers
        assert session.status == "inactive"
        assert session.mirror_mouse is True
        assert session.mirror_keyboard is True
        assert session.mirror_scroll is True
        assert session.mirror_navigation is True
        assert session.delay_variance_ms == 100

    @pytest.mark.asyncio
    async def test_create_session_with_custom_options(self, repository, test_profiles):
        """Should create session with custom mirroring options."""
        session = await repository.create(
            name="Custom Session",
            master_profile_id=test_profiles[0]["id"],
            follower_profile_ids=[test_profiles[1]["id"]],
            mirror_mouse=True,
            mirror_keyboard=False,
            mirror_scroll=True,
            mirror_navigation=False,
            delay_variance_ms=200,
        )

        assert session.mirror_keyboard is False
        assert session.mirror_navigation is False
        assert session.delay_variance_ms == 200

    @pytest.mark.asyncio
    async def test_get_by_id(self, repository, test_profiles):
        """Should retrieve a session by ID."""
        created = await repository.create(
            name="Session to Retrieve",
            master_profile_id=test_profiles[0]["id"],
            follower_profile_ids=[test_profiles[1]["id"]],
        )

        retrieved = await repository.get_by_id(created.id)

        assert retrieved is not None
        assert retrieved.id == created.id
        assert retrieved.name == "Session to Retrieve"

    @pytest.mark.asyncio
    async def test_get_by_id_not_found(self, repository, test_profiles):
        """Should return None for non-existent ID."""
        result = await repository.get_by_id("non-existent-id")
        assert result is None

    @pytest.mark.asyncio
    async def test_get_all(self, repository, test_profiles):
        """Should retrieve all sessions."""
        await repository.create(
            name="Session 1",
            master_profile_id=test_profiles[0]["id"],
            follower_profile_ids=[test_profiles[1]["id"]],
        )
        await repository.create(
            name="Session 2",
            master_profile_id=test_profiles[2]["id"],
            follower_profile_ids=[test_profiles[3]["id"]],
        )

        sessions, total = await repository.get_all()

        assert len(sessions) >= 2
        assert total >= 2

    @pytest.mark.asyncio
    async def test_get_all_with_status_filter(self, repository, test_profiles):
        """Should filter sessions by status."""
        session1 = await repository.create(
            name="Active Session",
            master_profile_id=test_profiles[0]["id"],
            follower_profile_ids=[test_profiles[1]["id"]],
        )
        await repository.update_status(session1.id, "active")

        await repository.create(
            name="Inactive Session",
            master_profile_id=test_profiles[2]["id"],
            follower_profile_ids=[test_profiles[3]["id"]],
        )

        active_sessions, _ = await repository.get_all(status="active")

        for session in active_sessions:
            assert session.status == "active"

    @pytest.mark.asyncio
    async def test_get_all_with_pagination(self, repository, test_profiles):
        """Should respect pagination parameters."""
        # Create sessions using same profiles (FK allows this)
        for i in range(5):
            await repository.create(
                name=f"Session {i}",
                master_profile_id=test_profiles[0]["id"],
                follower_profile_ids=[test_profiles[1]["id"]],
            )

        sessions, total = await repository.get_all(limit=2, offset=1)

        assert len(sessions) == 2
        assert total >= 5

    @pytest.mark.asyncio
    async def test_update_session(self, repository, test_profiles):
        """Should update session properties."""
        session = await repository.create(
            name="Original Name",
            master_profile_id=test_profiles[0]["id"],
            follower_profile_ids=[test_profiles[1]["id"]],
            delay_variance_ms=100,
        )

        updated = await repository.update(
            session.id,
            name="Updated Name",
            follower_profile_ids=[test_profiles[1]["id"], test_profiles[2]["id"], test_profiles[3]["id"]],
            delay_variance_ms=250,
        )

        assert updated is not None
        assert updated.name == "Updated Name"
        assert len(updated.follower_profile_ids) == 3
        assert updated.delay_variance_ms == 250

    @pytest.mark.asyncio
    async def test_update_mirroring_options(self, repository, test_profiles):
        """Should update mirroring options."""
        session = await repository.create(
            name="Test Session",
            master_profile_id=test_profiles[0]["id"],
            follower_profile_ids=[test_profiles[1]["id"]],
        )

        updated = await repository.update(
            session.id,
            mirror_mouse=False,
            mirror_keyboard=False,
        )

        assert updated.mirror_mouse is False
        assert updated.mirror_keyboard is False
        assert updated.mirror_scroll is True  # Unchanged
        assert updated.mirror_navigation is True  # Unchanged

    @pytest.mark.asyncio
    async def test_update_session_not_found(self, repository, test_profiles):
        """Should return None for non-existent session."""
        result = await repository.update("non-existent-id", name="New Name")
        assert result is None

    @pytest.mark.asyncio
    async def test_update_status_to_active(self, repository, test_profiles):
        """Should update status to active and set last_active_at."""
        session = await repository.create(
            name="Test Session",
            master_profile_id=test_profiles[0]["id"],
            follower_profile_ids=[test_profiles[1]["id"]],
        )

        success = await repository.update_status(session.id, "active")

        assert success is True
        updated = await repository.get_by_id(session.id)
        assert updated.status == "active"
        assert updated.last_active_at is not None

    @pytest.mark.asyncio
    async def test_update_status_to_inactive(self, repository, test_profiles):
        """Should update status to inactive and clear last_active_at."""
        session = await repository.create(
            name="Test Session",
            master_profile_id=test_profiles[0]["id"],
            follower_profile_ids=[test_profiles[1]["id"]],
        )
        await repository.update_status(session.id, "active")

        success = await repository.update_status(session.id, "inactive")

        assert success is True
        updated = await repository.get_by_id(session.id)
        assert updated.status == "inactive"
        assert updated.last_active_at is None

    @pytest.mark.asyncio
    async def test_update_status_to_paused(self, repository, test_profiles):
        """Should update status to paused."""
        session = await repository.create(
            name="Test Session",
            master_profile_id=test_profiles[0]["id"],
            follower_profile_ids=[test_profiles[1]["id"]],
        )
        await repository.update_status(session.id, "active")

        success = await repository.update_status(session.id, "paused")

        assert success is True
        updated = await repository.get_by_id(session.id)
        assert updated.status == "paused"

    @pytest.mark.asyncio
    async def test_delete_session(self, repository, test_profiles):
        """Should delete a session."""
        session = await repository.create(
            name="Session to Delete",
            master_profile_id=test_profiles[0]["id"],
            follower_profile_ids=[test_profiles[1]["id"]],
        )

        deleted = await repository.delete(session.id)

        assert deleted is True
        retrieved = await repository.get_by_id(session.id)
        assert retrieved is None

    @pytest.mark.asyncio
    async def test_delete_session_not_found(self, repository, test_profiles):
        """Should return False for non-existent session."""
        deleted = await repository.delete("non-existent-id")
        assert deleted is False

    @pytest.mark.asyncio
    async def test_get_by_master_profile(self, repository, test_profiles):
        """Should get all sessions where profile is master."""
        master_id = test_profiles[0]["id"]

        await repository.create(
            name="Session A",
            master_profile_id=master_id,
            follower_profile_ids=[test_profiles[1]["id"]],
        )
        await repository.create(
            name="Session B",
            master_profile_id=master_id,
            follower_profile_ids=[test_profiles[2]["id"]],
        )
        await repository.create(
            name="Other Session",
            master_profile_id=test_profiles[3]["id"],
            follower_profile_ids=[test_profiles[1]["id"]],
        )

        sessions = await repository.get_by_master_profile(master_id)

        assert len(sessions) == 2
        for session in sessions:
            assert session.master_profile_id == master_id

    @pytest.mark.asyncio
    async def test_get_active_sessions(self, repository, test_profiles):
        """Should get all active sessions."""
        session1 = await repository.create(
            name="Active Session 1",
            master_profile_id=test_profiles[0]["id"],
            follower_profile_ids=[test_profiles[1]["id"]],
        )
        await repository.update_status(session1.id, "active")

        session2 = await repository.create(
            name="Active Session 2",
            master_profile_id=test_profiles[2]["id"],
            follower_profile_ids=[test_profiles[3]["id"]],
        )
        await repository.update_status(session2.id, "active")

        await repository.create(
            name="Inactive Session",
            master_profile_id=test_profiles[0]["id"],
            follower_profile_ids=[test_profiles[2]["id"]],
        )

        active = await repository.get_active_sessions()

        assert len(active) >= 2
        for session in active:
            assert session.status == "active"

    @pytest.mark.asyncio
    async def test_follower_ids_preserved(self, repository, test_profiles):
        """Should preserve follower IDs list correctly."""
        follower_ids = [
            test_profiles[1]["id"],
            test_profiles[2]["id"],
            test_profiles[3]["id"],
        ]

        session = await repository.create(
            name="Multi-follower Session",
            master_profile_id=test_profiles[0]["id"],
            follower_profile_ids=follower_ids,
        )

        retrieved = await repository.get_by_id(session.id)

        assert retrieved.follower_profile_ids == follower_ids
        assert len(retrieved.follower_profile_ids) == 3
