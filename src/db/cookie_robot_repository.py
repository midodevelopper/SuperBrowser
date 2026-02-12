"""
Cookie Robot Repository

Database operations for cookie robot sites and warming runs.
"""

import json
import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Literal

import structlog

from src.db.repository import get_db

logger = structlog.get_logger(__name__)


@dataclass
class CookieRobotSite:
    """Cookie robot site configuration."""

    id: str
    url: str
    name: str
    category: str | None
    warm_duration_seconds: int
    scroll_behavior: str
    click_elements: list[str] | None
    actions: list[dict[str, Any]] | None
    enabled: bool
    is_default: bool
    created_at: int


@dataclass
class CookieRobotRun:
    """Cookie robot run record."""

    id: str
    profile_id: str
    status: str  # pending, running, completed, failed, cancelled
    sites_total: int
    sites_visited: int
    sites_failed: int
    cookies_collected: int
    localstorage_items: int
    started_at: int | None
    completed_at: int | None
    duration_seconds: int | None
    error_message: str | None
    log: list[dict[str, Any]] | None
    created_at: int


class CookieRobotSiteRepository:
    """Repository for cookie robot sites."""

    @staticmethod
    async def create(
        url: str,
        name: str,
        category: str | None = None,
        warm_duration_seconds: int = 30,
        scroll_behavior: str = "medium",
        click_elements: list[str] | None = None,
        actions: list[dict[str, Any]] | None = None,
        enabled: bool = True,
        is_default: bool = False,
    ) -> CookieRobotSite:
        """
        Create a new warming site.

        Args:
            url: Site URL
            name: Display name
            category: Category (search, social, shopping, etc.)
            warm_duration_seconds: How long to spend on site
            scroll_behavior: none, light, medium, heavy
            click_elements: CSS selectors to click
            actions: Custom actions to perform
            enabled: Whether site is active
            is_default: Whether this is a default site

        Returns:
            Created site object
        """
        async with get_db() as db:
            site_id = str(uuid.uuid4())
            now = int(datetime.utcnow().timestamp())
            click_elements_json = json.dumps(click_elements) if click_elements else None
            actions_json = json.dumps(actions) if actions else None

            await db.execute(
                """
                INSERT INTO cookie_robot_sites (
                    id, url, name, category, warm_duration_seconds,
                    scroll_behavior, click_elements, actions, enabled, is_default, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    site_id, url, name, category, warm_duration_seconds,
                    scroll_behavior, click_elements_json, actions_json,
                    enabled, is_default, now
                ),
            )
            await db.commit()

            logger.info("cookie_robot_site_created", site_id=site_id, url=url)

            return CookieRobotSite(
                id=site_id,
                url=url,
                name=name,
                category=category,
                warm_duration_seconds=warm_duration_seconds,
                scroll_behavior=scroll_behavior,
                click_elements=click_elements,
                actions=actions,
                enabled=enabled,
                is_default=is_default,
                created_at=now,
            )

    @staticmethod
    async def get_by_id(site_id: str) -> CookieRobotSite | None:
        """Get a site by ID."""
        async with get_db() as db:
            cursor = await db.execute(
                "SELECT * FROM cookie_robot_sites WHERE id = ?",
                (site_id,),
            )
            row = await cursor.fetchone()

            if not row:
                return None

            return CookieRobotSite(
                id=row["id"],
                url=row["url"],
                name=row["name"],
                category=row["category"],
                warm_duration_seconds=row["warm_duration_seconds"],
                scroll_behavior=row["scroll_behavior"],
                click_elements=json.loads(row["click_elements"]) if row["click_elements"] else None,
                actions=json.loads(row["actions"]) if row["actions"] else None,
                enabled=bool(row["enabled"]),
                is_default=bool(row["is_default"]),
                created_at=row["created_at"],
            )

    @staticmethod
    async def get_all(
        enabled_only: bool = False,
        category: str | None = None,
    ) -> list[CookieRobotSite]:
        """
        Get all warming sites.

        Args:
            enabled_only: Only return enabled sites
            category: Filter by category

        Returns:
            List of sites
        """
        async with get_db() as db:
            conditions = []
            params: list = []

            if enabled_only:
                conditions.append("enabled = TRUE")
            if category:
                conditions.append("category = ?")
                params.append(category)

            where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""

            cursor = await db.execute(
                f"SELECT * FROM cookie_robot_sites {where_clause} ORDER BY name",
                params,
            )
            rows = await cursor.fetchall()

            return [
                CookieRobotSite(
                    id=row["id"],
                    url=row["url"],
                    name=row["name"],
                    category=row["category"],
                    warm_duration_seconds=row["warm_duration_seconds"],
                    scroll_behavior=row["scroll_behavior"],
                    click_elements=json.loads(row["click_elements"]) if row["click_elements"] else None,
                    actions=json.loads(row["actions"]) if row["actions"] else None,
                    enabled=bool(row["enabled"]),
                    is_default=bool(row["is_default"]),
                    created_at=row["created_at"],
                )
                for row in rows
            ]

    @staticmethod
    async def update(
        site_id: str,
        url: str | None = None,
        name: str | None = None,
        category: str | None = None,
        warm_duration_seconds: int | None = None,
        scroll_behavior: str | None = None,
        click_elements: list[str] | None = None,
        actions: list[dict[str, Any]] | None = None,
        enabled: bool | None = None,
    ) -> CookieRobotSite | None:
        """Update a site."""
        async with get_db() as db:
            updates = []
            params: list = []

            if url is not None:
                updates.append("url = ?")
                params.append(url)
            if name is not None:
                updates.append("name = ?")
                params.append(name)
            if category is not None:
                updates.append("category = ?")
                params.append(category)
            if warm_duration_seconds is not None:
                updates.append("warm_duration_seconds = ?")
                params.append(warm_duration_seconds)
            if scroll_behavior is not None:
                updates.append("scroll_behavior = ?")
                params.append(scroll_behavior)
            if click_elements is not None:
                updates.append("click_elements = ?")
                params.append(json.dumps(click_elements))
            if actions is not None:
                updates.append("actions = ?")
                params.append(json.dumps(actions))
            if enabled is not None:
                updates.append("enabled = ?")
                params.append(enabled)

            if not updates:
                return await CookieRobotSiteRepository.get_by_id(site_id)

            params.append(site_id)

            await db.execute(
                f"UPDATE cookie_robot_sites SET {', '.join(updates)} WHERE id = ?",
                params,
            )
            await db.commit()

            logger.info("cookie_robot_site_updated", site_id=site_id)

        return await CookieRobotSiteRepository.get_by_id(site_id)

    @staticmethod
    async def delete(site_id: str) -> bool:
        """Delete a site."""
        async with get_db() as db:
            cursor = await db.execute(
                "DELETE FROM cookie_robot_sites WHERE id = ?",
                (site_id,),
            )
            await db.commit()

            deleted = cursor.rowcount > 0
            if deleted:
                logger.info("cookie_robot_site_deleted", site_id=site_id)

            return deleted


class CookieRobotRunRepository:
    """Repository for cookie robot runs."""

    @staticmethod
    async def create(profile_id: str, sites_total: int = 0) -> CookieRobotRun:
        """
        Create a new warming run record.

        Args:
            profile_id: Profile being warmed
            sites_total: Total number of sites to visit

        Returns:
            Created run object
        """
        async with get_db() as db:
            run_id = str(uuid.uuid4())
            now = int(datetime.utcnow().timestamp())

            await db.execute(
                """
                INSERT INTO cookie_robot_runs (
                    id, profile_id, status, sites_total, created_at
                )
                VALUES (?, ?, 'pending', ?, ?)
                """,
                (run_id, profile_id, sites_total, now),
            )
            await db.commit()

            logger.info(
                "cookie_robot_run_created",
                run_id=run_id,
                profile_id=profile_id,
            )

            return CookieRobotRun(
                id=run_id,
                profile_id=profile_id,
                status="pending",
                sites_total=sites_total,
                sites_visited=0,
                sites_failed=0,
                cookies_collected=0,
                localstorage_items=0,
                started_at=None,
                completed_at=None,
                duration_seconds=None,
                error_message=None,
                log=None,
                created_at=now,
            )

    @staticmethod
    async def get_by_id(run_id: str) -> CookieRobotRun | None:
        """Get a run by ID."""
        async with get_db() as db:
            cursor = await db.execute(
                "SELECT * FROM cookie_robot_runs WHERE id = ?",
                (run_id,),
            )
            row = await cursor.fetchone()

            if not row:
                return None

            return CookieRobotRun(
                id=row["id"],
                profile_id=row["profile_id"],
                status=row["status"],
                sites_total=row["sites_total"],
                sites_visited=row["sites_visited"],
                sites_failed=row["sites_failed"],
                cookies_collected=row["cookies_collected"],
                localstorage_items=row["localstorage_items"],
                started_at=row["started_at"],
                completed_at=row["completed_at"],
                duration_seconds=row["duration_seconds"],
                error_message=row["error_message"],
                log=json.loads(row["log"]) if row["log"] else None,
                created_at=row["created_at"],
            )

    @staticmethod
    async def get_by_profile(
        profile_id: str,
        limit: int = 10,
    ) -> list[CookieRobotRun]:
        """Get runs for a profile."""
        async with get_db() as db:
            cursor = await db.execute(
                """
                SELECT * FROM cookie_robot_runs
                WHERE profile_id = ?
                ORDER BY created_at DESC
                LIMIT ?
                """,
                (profile_id, limit),
            )
            rows = await cursor.fetchall()

            return [
                CookieRobotRun(
                    id=row["id"],
                    profile_id=row["profile_id"],
                    status=row["status"],
                    sites_total=row["sites_total"],
                    sites_visited=row["sites_visited"],
                    sites_failed=row["sites_failed"],
                    cookies_collected=row["cookies_collected"],
                    localstorage_items=row["localstorage_items"],
                    started_at=row["started_at"],
                    completed_at=row["completed_at"],
                    duration_seconds=row["duration_seconds"],
                    error_message=row["error_message"],
                    log=json.loads(row["log"]) if row["log"] else None,
                    created_at=row["created_at"],
                )
                for row in rows
            ]

    @staticmethod
    async def update_status(
        run_id: str,
        status: Literal["pending", "running", "completed", "failed", "cancelled"],
        error_message: str | None = None,
    ) -> bool:
        """Update run status."""
        async with get_db() as db:
            now = int(datetime.utcnow().timestamp())

            updates = ["status = ?"]
            params: list = [status]

            if status == "running":
                updates.append("started_at = ?")
                params.append(now)
            elif status in ("completed", "failed", "cancelled"):
                updates.append("completed_at = ?")
                params.append(now)

                # Calculate duration if started
                cursor = await db.execute(
                    "SELECT started_at FROM cookie_robot_runs WHERE id = ?",
                    (run_id,),
                )
                row = await cursor.fetchone()
                if row and row["started_at"]:
                    duration = now - row["started_at"]
                    updates.append("duration_seconds = ?")
                    params.append(duration)

            if error_message:
                updates.append("error_message = ?")
                params.append(error_message)

            params.append(run_id)

            cursor = await db.execute(
                f"UPDATE cookie_robot_runs SET {', '.join(updates)} WHERE id = ?",
                params,
            )
            await db.commit()

            updated = cursor.rowcount > 0
            if updated:
                logger.info(
                    "cookie_robot_run_status_updated",
                    run_id=run_id,
                    status=status,
                )

            return updated

    @staticmethod
    async def update_progress(
        run_id: str,
        sites_visited: int | None = None,
        sites_failed: int | None = None,
        cookies_collected: int | None = None,
        localstorage_items: int | None = None,
    ) -> bool:
        """Update run progress."""
        async with get_db() as db:
            updates = []
            params: list = []

            if sites_visited is not None:
                updates.append("sites_visited = ?")
                params.append(sites_visited)
            if sites_failed is not None:
                updates.append("sites_failed = ?")
                params.append(sites_failed)
            if cookies_collected is not None:
                updates.append("cookies_collected = ?")
                params.append(cookies_collected)
            if localstorage_items is not None:
                updates.append("localstorage_items = ?")
                params.append(localstorage_items)

            if not updates:
                return True

            params.append(run_id)

            cursor = await db.execute(
                f"UPDATE cookie_robot_runs SET {', '.join(updates)} WHERE id = ?",
                params,
            )
            await db.commit()

            return cursor.rowcount > 0

    @staticmethod
    async def append_log(run_id: str, entry: dict[str, Any]) -> bool:
        """Append a log entry to the run."""
        async with get_db() as db:
            # Get current log
            cursor = await db.execute(
                "SELECT log FROM cookie_robot_runs WHERE id = ?",
                (run_id,),
            )
            row = await cursor.fetchone()

            if not row:
                return False

            current_log = json.loads(row["log"]) if row["log"] else []
            current_log.append(entry)

            await db.execute(
                "UPDATE cookie_robot_runs SET log = ? WHERE id = ?",
                (json.dumps(current_log), run_id),
            )
            await db.commit()

            return True

    @staticmethod
    async def get_active_run(profile_id: str) -> CookieRobotRun | None:
        """Get any active run for a profile."""
        async with get_db() as db:
            cursor = await db.execute(
                """
                SELECT * FROM cookie_robot_runs
                WHERE profile_id = ? AND status IN ('pending', 'running')
                ORDER BY created_at DESC
                LIMIT 1
                """,
                (profile_id,),
            )
            row = await cursor.fetchone()

            if not row:
                return None

            return CookieRobotRun(
                id=row["id"],
                profile_id=row["profile_id"],
                status=row["status"],
                sites_total=row["sites_total"],
                sites_visited=row["sites_visited"],
                sites_failed=row["sites_failed"],
                cookies_collected=row["cookies_collected"],
                localstorage_items=row["localstorage_items"],
                started_at=row["started_at"],
                completed_at=row["completed_at"],
                duration_seconds=row["duration_seconds"],
                error_message=row["error_message"],
                log=json.loads(row["log"]) if row["log"] else None,
                created_at=row["created_at"],
            )
