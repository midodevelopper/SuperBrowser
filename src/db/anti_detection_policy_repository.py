"""
Anti-Detection Policy Repository

Database operations for anti-detection policy management.
M3 milestone implementation.
"""

import json
import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Any

import structlog

from src.db.repository import get_db

logger = structlog.get_logger(__name__)


@dataclass
class AntiDetectionPolicy:
    """Anti-detection policy model."""

    id: str
    name: str
    enabled: bool
    seed: str | None
    techniques: dict[str, Any] | None
    aggressiveness: str
    last_test: dict[str, Any] | None
    created_at: int


class AntiDetectionPolicyRepository:
    """Repository for anti-detection policy database operations."""

    @staticmethod
    async def create(
        name: str,
        enabled: bool = False,
        seed: str | None = None,
        techniques: dict[str, Any] | None = None,
        aggressiveness: str = "balanced",
    ) -> AntiDetectionPolicy:
        """
        Create a new anti-detection policy.

        Args:
            name: Policy name
            enabled: Whether policy is active
            seed: Seed for deterministic fingerprinting
            techniques: Dict of technique configurations
            aggressiveness: 'qa', 'balanced', or 'aggressive'

        Returns:
            Created AntiDetectionPolicy object
        """
        async with get_db() as db:
            policy_id = str(uuid.uuid4())
            now = int(datetime.utcnow().timestamp())
            techniques_json = json.dumps(techniques) if techniques else None

            await db.execute(
                """
                INSERT INTO anti_detection_policies (id, name, enabled, seed, techniques_json, aggressiveness, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (policy_id, name, enabled, seed, techniques_json, aggressiveness, now),
            )
            await db.commit()

            logger.info(
                "anti_detection_policy_created",
                policy_id=policy_id,
                name=name,
                aggressiveness=aggressiveness,
            )

            return AntiDetectionPolicy(
                id=policy_id,
                name=name,
                enabled=enabled,
                seed=seed,
                techniques=techniques,
                aggressiveness=aggressiveness,
                last_test=None,
                created_at=now,
            )

    @staticmethod
    async def get_by_id(policy_id: str) -> AntiDetectionPolicy | None:
        """Get an anti-detection policy by ID."""
        async with get_db() as db:
            cursor = await db.execute(
                "SELECT * FROM anti_detection_policies WHERE id = ?",
                (policy_id,),
            )
            row = await cursor.fetchone()

            if not row:
                return None

            return AntiDetectionPolicy(
                id=row["id"],
                name=row["name"],
                enabled=bool(row["enabled"]),
                seed=row["seed"],
                techniques=json.loads(row["techniques_json"]) if row["techniques_json"] else None,
                aggressiveness=row["aggressiveness"],
                last_test=json.loads(row["last_test_json"]) if row["last_test_json"] else None,
                created_at=row["created_at"],
            )

    @staticmethod
    async def get_by_name(name: str) -> AntiDetectionPolicy | None:
        """Get an anti-detection policy by name."""
        async with get_db() as db:
            cursor = await db.execute(
                "SELECT * FROM anti_detection_policies WHERE name = ?",
                (name,),
            )
            row = await cursor.fetchone()

            if not row:
                return None

            return AntiDetectionPolicy(
                id=row["id"],
                name=row["name"],
                enabled=bool(row["enabled"]),
                seed=row["seed"],
                techniques=json.loads(row["techniques_json"]) if row["techniques_json"] else None,
                aggressiveness=row["aggressiveness"],
                last_test=json.loads(row["last_test_json"]) if row["last_test_json"] else None,
                created_at=row["created_at"],
            )

    @staticmethod
    async def get_all(
        limit: int = 100,
        offset: int = 0,
        enabled_only: bool = False,
    ) -> tuple[list[AntiDetectionPolicy], int]:
        """
        Get all anti-detection policies.

        Args:
            limit: Maximum items
            offset: Skip items
            enabled_only: Only return enabled policies

        Returns:
            Tuple of (policies list, total count)
        """
        async with get_db() as db:
            where_clause = "WHERE enabled = 1" if enabled_only else ""

            # Get total count
            cursor = await db.execute(
                f"SELECT COUNT(*) as count FROM anti_detection_policies {where_clause}",
            )
            row = await cursor.fetchone()
            total = row["count"]

            # Get policies
            cursor = await db.execute(
                f"""
                SELECT * FROM anti_detection_policies
                {where_clause}
                ORDER BY name
                LIMIT ? OFFSET ?
                """,
                (limit, offset),
            )
            rows = await cursor.fetchall()

            policies = [
                AntiDetectionPolicy(
                    id=row["id"],
                    name=row["name"],
                    enabled=bool(row["enabled"]),
                    seed=row["seed"],
                    techniques=json.loads(row["techniques_json"]) if row["techniques_json"] else None,
                    aggressiveness=row["aggressiveness"],
                    last_test=json.loads(row["last_test_json"]) if row["last_test_json"] else None,
                    created_at=row["created_at"],
                )
                for row in rows
            ]

            return policies, total

    @staticmethod
    async def update(
        policy_id: str,
        name: str | None = None,
        enabled: bool | None = None,
        seed: str | None = None,
        techniques: dict[str, Any] | None = None,
        aggressiveness: str | None = None,
        last_test: dict[str, Any] | None = None,
    ) -> AntiDetectionPolicy | None:
        """Update an anti-detection policy."""
        async with get_db() as db:
            # Build update query
            updates = []
            params: list = []

            if name is not None:
                updates.append("name = ?")
                params.append(name)
            if enabled is not None:
                updates.append("enabled = ?")
                params.append(enabled)
            if seed is not None:
                updates.append("seed = ?")
                params.append(seed)
            if techniques is not None:
                updates.append("techniques_json = ?")
                params.append(json.dumps(techniques))
            if aggressiveness is not None:
                updates.append("aggressiveness = ?")
                params.append(aggressiveness)
            if last_test is not None:
                updates.append("last_test_json = ?")
                params.append(json.dumps(last_test))

            if not updates:
                return await AntiDetectionPolicyRepository.get_by_id(policy_id)

            params.append(policy_id)

            await db.execute(
                f"UPDATE anti_detection_policies SET {', '.join(updates)} WHERE id = ?",
                params,
            )
            await db.commit()

            logger.info("anti_detection_policy_updated", policy_id=policy_id)

        return await AntiDetectionPolicyRepository.get_by_id(policy_id)

    @staticmethod
    async def delete(policy_id: str) -> bool:
        """Delete an anti-detection policy."""
        async with get_db() as db:
            cursor = await db.execute(
                "DELETE FROM anti_detection_policies WHERE id = ?",
                (policy_id,),
            )
            await db.commit()

            deleted = cursor.rowcount > 0
            if deleted:
                logger.info("anti_detection_policy_deleted", policy_id=policy_id)

            return deleted

    @staticmethod
    async def update_last_test(
        policy_id: str,
        test_results: dict[str, Any],
    ) -> bool:
        """
        Update the last test results for a policy.

        Args:
            policy_id: Policy UUID
            test_results: Test results dict

        Returns:
            True if updated successfully
        """
        async with get_db() as db:
            cursor = await db.execute(
                "UPDATE anti_detection_policies SET last_test_json = ? WHERE id = ?",
                (json.dumps(test_results), policy_id),
            )
            await db.commit()

            updated = cursor.rowcount > 0
            if updated:
                logger.info(
                    "anti_detection_policy_test_updated",
                    policy_id=policy_id,
                )

            return updated
