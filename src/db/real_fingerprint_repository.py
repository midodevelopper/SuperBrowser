"""
Real Fingerprint Repository

Database operations for imported real device fingerprints.
Supports exclusive assignment to profiles for high-fidelity spoofing.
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
class RealFingerprint:
    """Real fingerprint data model."""

    id: str
    name: str | None
    platform: str
    browser: str
    browser_version: str | None
    os_version: str | None
    location_hint: str | None
    fingerprint_json: dict[str, Any]
    canvas_hash: str | None
    webgl_hash: str | None
    audio_hash: str | None
    fonts_hash: str | None
    is_exclusive: bool
    reserved_by_profile_id: str | None
    usage_count: int
    source: str | None
    created_at: int


@dataclass
class RealFingerprintStats:
    """Statistics for real fingerprints."""

    total: int
    available: int
    reserved: int
    exclusive: int
    by_platform: dict[str, int]
    by_browser: dict[str, int]


class RealFingerprintRepository:
    """Repository for real fingerprint database operations."""

    @staticmethod
    async def create(
        platform: str,
        browser: str,
        fingerprint_json: dict[str, Any],
        name: str | None = None,
        browser_version: str | None = None,
        os_version: str | None = None,
        location_hint: str | None = None,
        canvas_hash: str | None = None,
        webgl_hash: str | None = None,
        audio_hash: str | None = None,
        fonts_hash: str | None = None,
        is_exclusive: bool = False,
        source: str | None = None,
    ) -> RealFingerprint:
        """
        Create a new real fingerprint record.

        Args:
            platform: Platform (windows, macos, linux, android, ios)
            browser: Browser name (chrome, firefox, safari, edge)
            fingerprint_json: Complete fingerprint data
            name: Optional name/label
            browser_version: Browser version
            os_version: OS version
            location_hint: Geographic hint
            canvas_hash: Canvas fingerprint hash
            webgl_hash: WebGL fingerprint hash
            audio_hash: Audio fingerprint hash
            fonts_hash: Fonts fingerprint hash
            is_exclusive: Whether only one profile can use it
            source: Where fingerprint came from

        Returns:
            Created RealFingerprint object
        """
        async with get_db() as db:
            fp_id = str(uuid.uuid4())
            now = int(datetime.utcnow().timestamp())
            fp_json_str = json.dumps(fingerprint_json)

            await db.execute(
                """
                INSERT INTO real_fingerprints (
                    id, name, platform, browser, browser_version, os_version,
                    location_hint, fingerprint_json, canvas_hash, webgl_hash,
                    audio_hash, fonts_hash, is_exclusive, source, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    fp_id, name, platform, browser, browser_version, os_version,
                    location_hint, fp_json_str, canvas_hash, webgl_hash,
                    audio_hash, fonts_hash, is_exclusive, source, now
                ),
            )
            await db.commit()

            logger.info(
                "real_fingerprint_created",
                fingerprint_id=fp_id,
                platform=platform,
                browser=browser,
            )

            return RealFingerprint(
                id=fp_id,
                name=name,
                platform=platform,
                browser=browser,
                browser_version=browser_version,
                os_version=os_version,
                location_hint=location_hint,
                fingerprint_json=fingerprint_json,
                canvas_hash=canvas_hash,
                webgl_hash=webgl_hash,
                audio_hash=audio_hash,
                fonts_hash=fonts_hash,
                is_exclusive=is_exclusive,
                reserved_by_profile_id=None,
                usage_count=0,
                source=source,
                created_at=now,
            )

    @staticmethod
    async def get_by_id(fingerprint_id: str) -> RealFingerprint | None:
        """Get a fingerprint by ID."""
        async with get_db() as db:
            cursor = await db.execute(
                "SELECT * FROM real_fingerprints WHERE id = ?",
                (fingerprint_id,),
            )
            row = await cursor.fetchone()

            if not row:
                return None

            return RealFingerprint(
                id=row["id"],
                name=row["name"],
                platform=row["platform"],
                browser=row["browser"],
                browser_version=row["browser_version"],
                os_version=row["os_version"],
                location_hint=row["location_hint"],
                fingerprint_json=json.loads(row["fingerprint_json"]),
                canvas_hash=row["canvas_hash"],
                webgl_hash=row["webgl_hash"],
                audio_hash=row["audio_hash"],
                fonts_hash=row["fonts_hash"],
                is_exclusive=bool(row["is_exclusive"]),
                reserved_by_profile_id=row["reserved_by_profile_id"],
                usage_count=row["usage_count"],
                source=row["source"],
                created_at=row["created_at"],
            )

    @staticmethod
    async def get_all(
        limit: int = 100,
        offset: int = 0,
        platform: str | None = None,
        browser: str | None = None,
        available_only: bool = False,
    ) -> tuple[list[RealFingerprint], int]:
        """
        Get all fingerprints with optional filtering.

        Args:
            limit: Maximum items
            offset: Skip items
            platform: Filter by platform
            browser: Filter by browser
            available_only: Only show unreserved fingerprints

        Returns:
            Tuple of (fingerprints list, total count)
        """
        async with get_db() as db:
            # Build query conditions
            conditions = []
            params: list = []

            if platform:
                conditions.append("platform = ?")
                params.append(platform)
            if browser:
                conditions.append("browser = ?")
                params.append(browser)
            if available_only:
                conditions.append("reserved_by_profile_id IS NULL")

            where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""

            # Get total count
            cursor = await db.execute(
                f"SELECT COUNT(*) as count FROM real_fingerprints {where_clause}",
                params,
            )
            row = await cursor.fetchone()
            total = row["count"]

            # Get fingerprints
            cursor = await db.execute(
                f"""
                SELECT * FROM real_fingerprints
                {where_clause}
                ORDER BY created_at DESC
                LIMIT ? OFFSET ?
                """,
                params + [limit, offset],
            )
            rows = await cursor.fetchall()

            fingerprints = [
                RealFingerprint(
                    id=row["id"],
                    name=row["name"],
                    platform=row["platform"],
                    browser=row["browser"],
                    browser_version=row["browser_version"],
                    os_version=row["os_version"],
                    location_hint=row["location_hint"],
                    fingerprint_json=json.loads(row["fingerprint_json"]),
                    canvas_hash=row["canvas_hash"],
                    webgl_hash=row["webgl_hash"],
                    audio_hash=row["audio_hash"],
                    fonts_hash=row["fonts_hash"],
                    is_exclusive=bool(row["is_exclusive"]),
                    reserved_by_profile_id=row["reserved_by_profile_id"],
                    usage_count=row["usage_count"],
                    source=row["source"],
                    created_at=row["created_at"],
                )
                for row in rows
            ]

            return fingerprints, total

    @staticmethod
    async def assign_to_profile(
        fingerprint_id: str,
        profile_id: str,
    ) -> bool:
        """
        Assign a fingerprint to a profile.

        For exclusive fingerprints, this reserves them so no other profile can use them.
        Non-exclusive fingerprints can be used by multiple profiles.

        Args:
            fingerprint_id: Fingerprint ID to assign
            profile_id: Profile ID to assign to

        Returns:
            True if successful, False if fingerprint not found or already reserved
        """
        async with get_db() as db:
            # Check current state
            cursor = await db.execute(
                "SELECT is_exclusive, reserved_by_profile_id FROM real_fingerprints WHERE id = ?",
                (fingerprint_id,),
            )
            row = await cursor.fetchone()

            if not row:
                return False

            # If exclusive and already reserved by another profile, fail
            if row["is_exclusive"] and row["reserved_by_profile_id"] and row["reserved_by_profile_id"] != profile_id:
                logger.warning(
                    "fingerprint_already_reserved",
                    fingerprint_id=fingerprint_id,
                    reserved_by=row["reserved_by_profile_id"],
                )
                return False

            # Update assignment and increment usage count
            await db.execute(
                """
                UPDATE real_fingerprints
                SET reserved_by_profile_id = ?, usage_count = usage_count + 1
                WHERE id = ?
                """,
                (profile_id, fingerprint_id),
            )
            await db.commit()

            logger.info(
                "fingerprint_assigned",
                fingerprint_id=fingerprint_id,
                profile_id=profile_id,
            )
            return True

    @staticmethod
    async def release_from_profile(fingerprint_id: str) -> bool:
        """
        Release a fingerprint from its assigned profile.

        Args:
            fingerprint_id: Fingerprint ID to release

        Returns:
            True if successful
        """
        async with get_db() as db:
            cursor = await db.execute(
                """
                UPDATE real_fingerprints
                SET reserved_by_profile_id = NULL
                WHERE id = ?
                """,
                (fingerprint_id,),
            )
            await db.commit()

            released = cursor.rowcount > 0
            if released:
                logger.info("fingerprint_released", fingerprint_id=fingerprint_id)

            return released

    @staticmethod
    async def bulk_import(
        fingerprints: list[dict[str, Any]],
        source: str | None = None,
    ) -> tuple[int, int]:
        """
        Bulk import fingerprints.

        Args:
            fingerprints: List of fingerprint dicts with at minimum:
                - platform
                - browser
                - fingerprint_json
            source: Source identifier for all imports

        Returns:
            Tuple of (successful_count, failed_count)
        """
        async with get_db() as db:
            success_count = 0
            fail_count = 0
            now = int(datetime.utcnow().timestamp())

            for fp in fingerprints:
                try:
                    fp_id = str(uuid.uuid4())
                    fp_json = fp.get("fingerprint_json", {})
                    if isinstance(fp_json, str):
                        fp_json_str = fp_json
                    else:
                        fp_json_str = json.dumps(fp_json)

                    await db.execute(
                        """
                        INSERT INTO real_fingerprints (
                            id, name, platform, browser, browser_version, os_version,
                            location_hint, fingerprint_json, canvas_hash, webgl_hash,
                            audio_hash, fonts_hash, is_exclusive, source, created_at
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            fp_id,
                            fp.get("name"),
                            fp.get("platform", "unknown"),
                            fp.get("browser", "unknown"),
                            fp.get("browser_version"),
                            fp.get("os_version"),
                            fp.get("location_hint"),
                            fp_json_str,
                            fp.get("canvas_hash"),
                            fp.get("webgl_hash"),
                            fp.get("audio_hash"),
                            fp.get("fonts_hash"),
                            fp.get("is_exclusive", False),
                            source or fp.get("source"),
                            now,
                        ),
                    )
                    success_count += 1
                except Exception as e:
                    logger.warning(
                        "bulk_import_fingerprint_failed",
                        error=str(e),
                    )
                    fail_count += 1

            await db.commit()

            logger.info(
                "bulk_import_complete",
                success=success_count,
                failed=fail_count,
                source=source,
            )

            return success_count, fail_count

    @staticmethod
    async def delete(fingerprint_id: str) -> bool:
        """Delete a fingerprint."""
        async with get_db() as db:
            cursor = await db.execute(
                "DELETE FROM real_fingerprints WHERE id = ?",
                (fingerprint_id,),
            )
            await db.commit()

            deleted = cursor.rowcount > 0
            if deleted:
                logger.info("real_fingerprint_deleted", fingerprint_id=fingerprint_id)

            return deleted

    @staticmethod
    async def get_stats() -> RealFingerprintStats:
        """Get statistics about fingerprints."""
        async with get_db() as db:
            # Total count
            cursor = await db.execute("SELECT COUNT(*) as count FROM real_fingerprints")
            row = await cursor.fetchone()
            total = row["count"]

            # Available (not reserved)
            cursor = await db.execute(
                "SELECT COUNT(*) as count FROM real_fingerprints WHERE reserved_by_profile_id IS NULL"
            )
            row = await cursor.fetchone()
            available = row["count"]

            # Reserved
            cursor = await db.execute(
                "SELECT COUNT(*) as count FROM real_fingerprints WHERE reserved_by_profile_id IS NOT NULL"
            )
            row = await cursor.fetchone()
            reserved = row["count"]

            # Exclusive
            cursor = await db.execute(
                "SELECT COUNT(*) as count FROM real_fingerprints WHERE is_exclusive = TRUE"
            )
            row = await cursor.fetchone()
            exclusive = row["count"]

            # By platform
            cursor = await db.execute(
                "SELECT platform, COUNT(*) as count FROM real_fingerprints GROUP BY platform"
            )
            rows = await cursor.fetchall()
            by_platform = {row["platform"]: row["count"] for row in rows}

            # By browser
            cursor = await db.execute(
                "SELECT browser, COUNT(*) as count FROM real_fingerprints GROUP BY browser"
            )
            rows = await cursor.fetchall()
            by_browser = {row["browser"]: row["count"] for row in rows}

            return RealFingerprintStats(
                total=total,
                available=available,
                reserved=reserved,
                exclusive=exclusive,
                by_platform=by_platform,
                by_browser=by_browser,
            )

    @staticmethod
    async def get_by_profile(profile_id: str) -> RealFingerprint | None:
        """Get the fingerprint assigned to a profile."""
        async with get_db() as db:
            cursor = await db.execute(
                "SELECT * FROM real_fingerprints WHERE reserved_by_profile_id = ?",
                (profile_id,),
            )
            row = await cursor.fetchone()

            if not row:
                return None

            return RealFingerprint(
                id=row["id"],
                name=row["name"],
                platform=row["platform"],
                browser=row["browser"],
                browser_version=row["browser_version"],
                os_version=row["os_version"],
                location_hint=row["location_hint"],
                fingerprint_json=json.loads(row["fingerprint_json"]),
                canvas_hash=row["canvas_hash"],
                webgl_hash=row["webgl_hash"],
                audio_hash=row["audio_hash"],
                fonts_hash=row["fonts_hash"],
                is_exclusive=bool(row["is_exclusive"]),
                reserved_by_profile_id=row["reserved_by_profile_id"],
                usage_count=row["usage_count"],
                source=row["source"],
                created_at=row["created_at"],
            )
