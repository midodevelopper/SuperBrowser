"""
Profile Repository

Database operations for profile management.
"""

import json
import os
import sys
from pathlib import Path
from typing import Any
from uuid import uuid4

import structlog

from src.db.models import Profile, current_timestamp
from src.db.repository import execute_insert, execute_query, execute_write, get_db

logger = structlog.get_logger(__name__)


def get_profiles_base_dir() -> Path:
    """Get the base directory for profile data directories."""
    if sys.platform == "win32":
        program_data = os.environ.get("ProgramData", "C:\\ProgramData")
        return Path(program_data) / "SuperBrowser" / "profiles"
    else:
        return Path.home() / ".superbrowser" / "profiles"


def generate_user_data_dir(profile_id: str) -> str:
    """Generate a user data directory path for a profile."""
    base_dir = get_profiles_base_dir()
    profile_dir = base_dir / profile_id
    profile_dir.mkdir(parents=True, exist_ok=True)
    return str(profile_dir)


class ProfileRepository:
    """Repository for profile database operations."""

    @staticmethod
    async def create(
        name: str,
        group_name: str | None = None,
        tags: list[str] | None = None,
        config: dict[str, Any] | None = None,
        anti_detection_policy_id: str | None = None,
        engine_type: str = "playwright",
    ) -> Profile:
        """
        Create a new profile.

        Args:
            name: Profile display name
            group_name: Optional group for organization
            tags: Optional tags for filtering
            config: Optional configuration JSON
            anti_detection_policy_id: Optional anti-detection policy ID
            engine_type: Browser engine type (default: playwright)

        Returns:
            Profile: Created profile
        """
        profile_id = str(uuid4())
        user_data_dir = generate_user_data_dir(profile_id)
        now = current_timestamp()

        tags_json = json.dumps(tags) if tags else None
        config_json = json.dumps(config) if config else None

        query = """
            INSERT INTO profiles (
                id, name, group_name, tags, user_data_dir, engine_type,
                config_json, anti_detection_policy_id, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        params = (
            profile_id,
            name,
            group_name,
            tags_json,
            user_data_dir,
            engine_type,
            config_json,
            anti_detection_policy_id,
            now,
            now,
        )

        await execute_insert(query, params)
        logger.info("profile_created", profile_id=profile_id, name=name)

        return Profile(
            id=profile_id,
            name=name,
            group_name=group_name,
            tags=tags,
            user_data_dir=user_data_dir,
            engine_type=engine_type,
            config_json=config,
            anti_detection_policy_id=anti_detection_policy_id,
            created_at=now,
            updated_at=now,
        )

    @staticmethod
    async def get_by_id(profile_id: str) -> Profile | None:
        """
        Get a profile by ID.

        Args:
            profile_id: Profile UUID

        Returns:
            Profile or None if not found
        """
        query = "SELECT * FROM profiles WHERE id = ?"
        rows = await execute_query(query, (profile_id,))

        if not rows:
            return None

        return ProfileRepository._row_to_profile(rows[0])

    @staticmethod
    async def get_all(
        limit: int = 100,
        offset: int = 0,
        group_name: str | None = None,
        tag: str | None = None,
    ) -> tuple[list[Profile], int]:
        """
        Get all profiles with pagination and optional filtering.

        Args:
            limit: Maximum items to return
            offset: Number of items to skip
            group_name: Filter by group name
            tag: Filter by tag

        Returns:
            Tuple of (profiles list, total count)
        """
        # Build query with filters
        where_clauses = []
        params: list[Any] = []

        if group_name:
            where_clauses.append("group_name = ?")
            params.append(group_name)

        if tag:
            # Tags are stored as JSON array, use LIKE for simple matching
            where_clauses.append("tags LIKE ?")
            params.append(f'%"{tag}"%')

        where_sql = ""
        if where_clauses:
            where_sql = "WHERE " + " AND ".join(where_clauses)

        # Get total count
        count_query = f"SELECT COUNT(*) as count FROM profiles {where_sql}"
        count_rows = await execute_query(count_query, tuple(params))
        total = count_rows[0]["count"] if count_rows else 0

        # Get paginated results
        query = f"""
            SELECT * FROM profiles {where_sql}
            ORDER BY created_at DESC
            LIMIT ? OFFSET ?
        """
        params.extend([limit, offset])
        rows = await execute_query(query, tuple(params))

        profiles = [ProfileRepository._row_to_profile(row) for row in rows]
        return profiles, total

    @staticmethod
    async def update(
        profile_id: str,
        name: str | None = None,
        group_name: str | None = None,
        tags: list[str] | None = None,
        config: dict[str, Any] | None = None,
        anti_detection_policy_id: str | None = None,
    ) -> Profile | None:
        """
        Update an existing profile.

        Args:
            profile_id: Profile UUID
            name: New name (optional)
            group_name: New group name (optional)
            tags: New tags (optional)
            config: New config (optional)
            anti_detection_policy_id: New policy ID (optional)

        Returns:
            Updated Profile or None if not found
        """
        # Build dynamic update query
        set_clauses = ["updated_at = ?"]
        params: list[Any] = [current_timestamp()]

        if name is not None:
            set_clauses.append("name = ?")
            params.append(name)

        if group_name is not None:
            set_clauses.append("group_name = ?")
            params.append(group_name)

        if tags is not None:
            set_clauses.append("tags = ?")
            params.append(json.dumps(tags))

        if config is not None:
            set_clauses.append("config_json = ?")
            params.append(json.dumps(config))

        if anti_detection_policy_id is not None:
            set_clauses.append("anti_detection_policy_id = ?")
            params.append(anti_detection_policy_id)

        params.append(profile_id)

        query = f"UPDATE profiles SET {', '.join(set_clauses)} WHERE id = ?"
        rows_affected = await execute_write(query, tuple(params))

        if rows_affected == 0:
            return None

        logger.info("profile_updated", profile_id=profile_id)
        return await ProfileRepository.get_by_id(profile_id)

    @staticmethod
    async def delete(profile_id: str) -> bool:
        """
        Delete a profile.

        Args:
            profile_id: Profile UUID

        Returns:
            True if deleted, False if not found
        """
        query = "DELETE FROM profiles WHERE id = ?"
        rows_affected = await execute_write(query, (profile_id,))

        if rows_affected > 0:
            logger.info("profile_deleted", profile_id=profile_id)
            return True
        return False

    @staticmethod
    async def clone(
        profile_id: str,
        new_name: str | None = None,
    ) -> Profile | None:
        """
        Clone an existing profile.

        Args:
            profile_id: Source profile UUID
            new_name: Name for the cloned profile

        Returns:
            Cloned Profile or None if source not found
        """
        source = await ProfileRepository.get_by_id(profile_id)
        if not source:
            return None

        clone_name = new_name or f"{source.name} (Copy)"

        return await ProfileRepository.create(
            name=clone_name,
            group_name=source.group_name,
            tags=source.tags,
            config=source.config_json,
            anti_detection_policy_id=source.anti_detection_policy_id,
            engine_type=source.engine_type,
        )

    @staticmethod
    def _row_to_profile(row: dict[str, Any]) -> Profile:
        """Convert a database row to a Profile object."""
        tags = None
        if row.get("tags"):
            try:
                tags = json.loads(row["tags"])
            except json.JSONDecodeError:
                tags = None

        config = None
        if row.get("config_json"):
            try:
                config = json.loads(row["config_json"])
            except json.JSONDecodeError:
                config = None

        return Profile(
            id=row["id"],
            name=row["name"],
            group_name=row.get("group_name"),
            tags=tags,
            user_data_dir=row["user_data_dir"],
            engine_type=row.get("engine_type", "playwright"),
            config_json=config,
            anti_detection_policy_id=row.get("anti_detection_policy_id"),
            tls_profile_id=row.get("tls_profile_id"),
            dns_resolver_id=row.get("dns_resolver_id"),
            native_shim_id=row.get("native_shim_id"),
            os_helper_action_id=row.get("os_helper_action_id"),
            created_at=row.get("created_at", 0),
            updated_at=row.get("updated_at", 0),
        )
