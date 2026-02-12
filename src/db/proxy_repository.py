"""
Proxy Repository

Database operations for proxy management.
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
class Proxy:
    """Proxy configuration model."""

    id: str
    name: str
    type: str  # http, https, socks4, socks5
    host: str
    port: int
    username: str | None
    password: str | None
    group_name: str | None
    tags: list[str] | None
    last_tested: int | None
    last_test_result: str | None
    created_at: int
    updated_at: int


class ProxyRepository:
    """Repository for proxy database operations."""

    @staticmethod
    async def create(
        name: str,
        proxy_type: str,
        host: str,
        port: int,
        username: str | None = None,
        password: str | None = None,
        group_name: str | None = None,
        tags: list[str] | None = None,
    ) -> Proxy:
        """
        Create a new proxy configuration.

        Args:
            name: Proxy name
            proxy_type: Proxy type (http, https, socks4, socks5)
            host: Proxy host
            port: Proxy port
            username: Optional auth username
            password: Optional auth password
            group_name: Optional group name
            tags: Optional tags list

        Returns:
            Created Proxy object
        """
        async with get_db() as db:
            proxy_id = str(uuid.uuid4())
            now = int(datetime.utcnow().timestamp())
            tags_json = json.dumps(tags) if tags else None

            await db.execute(
                """
                INSERT INTO proxies (id, name, type, host, port, username, password,
                                     group_name, tags_json, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (proxy_id, name, proxy_type, host, port, username, password,
                 group_name, tags_json, now, now),
            )
            await db.commit()

            logger.info(
                "proxy_created",
                proxy_id=proxy_id,
                name=name,
                type=proxy_type,
            )

            return Proxy(
                id=proxy_id,
                name=name,
                type=proxy_type,
                host=host,
                port=port,
                username=username,
                password=password,
                group_name=group_name,
                tags=tags,
                last_tested=None,
                last_test_result=None,
                created_at=now,
                updated_at=now,
            )

    @staticmethod
    async def get_by_id(proxy_id: str) -> Proxy | None:
        """Get a proxy by ID."""
        async with get_db() as db:
            cursor = await db.execute(
                "SELECT * FROM proxies WHERE id = ?",
                (proxy_id,),
            )
            row = await cursor.fetchone()

            if not row:
                return None

            return Proxy(
                id=row["id"],
                name=row["name"],
                type=row["type"],
                host=row["host"],
                port=row["port"],
                username=row["username"],
                password=row["password"],
                group_name=row["group_name"],
                tags=json.loads(row["tags_json"]) if row["tags_json"] else None,
                last_tested=row["last_tested"],
                last_test_result=row["last_test_result"],
                created_at=row["created_at"],
                updated_at=row["updated_at"],
            )

    @staticmethod
    async def get_by_name(name: str) -> Proxy | None:
        """Get a proxy by name."""
        async with get_db() as db:
            cursor = await db.execute(
                "SELECT * FROM proxies WHERE name = ?",
                (name,),
            )
            row = await cursor.fetchone()

            if not row:
                return None

            return Proxy(
                id=row["id"],
                name=row["name"],
                type=row["type"],
                host=row["host"],
                port=row["port"],
                username=row["username"],
                password=row["password"],
                group_name=row["group_name"],
                tags=json.loads(row["tags_json"]) if row["tags_json"] else None,
                last_tested=row["last_tested"],
                last_test_result=row["last_test_result"],
                created_at=row["created_at"],
                updated_at=row["updated_at"],
            )

    @staticmethod
    async def get_all(
        limit: int = 100,
        offset: int = 0,
        proxy_type: str | None = None,
        group_name: str | None = None,
    ) -> tuple[list[Proxy], int]:
        """
        Get all proxies with optional filtering.

        Args:
            limit: Maximum items
            offset: Skip items
            proxy_type: Filter by type
            group_name: Filter by group

        Returns:
            Tuple of (proxies list, total count)
        """
        async with get_db() as db:
            # Build query conditions
            conditions = []
            params: list = []

            if proxy_type:
                conditions.append("type = ?")
                params.append(proxy_type)
            if group_name:
                conditions.append("group_name = ?")
                params.append(group_name)

            where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""

            # Get total count
            cursor = await db.execute(
                f"SELECT COUNT(*) as count FROM proxies {where_clause}",
                params,
            )
            row = await cursor.fetchone()
            total = row["count"]

            # Get proxies
            cursor = await db.execute(
                f"""
                SELECT * FROM proxies
                {where_clause}
                ORDER BY name
                LIMIT ? OFFSET ?
                """,
                params + [limit, offset],
            )
            rows = await cursor.fetchall()

            proxies = [
                Proxy(
                    id=row["id"],
                    name=row["name"],
                    type=row["type"],
                    host=row["host"],
                    port=row["port"],
                    username=row["username"],
                    password=row["password"],
                    group_name=row["group_name"],
                    tags=json.loads(row["tags_json"]) if row["tags_json"] else None,
                    last_tested=row["last_tested"],
                    last_test_result=row["last_test_result"],
                    created_at=row["created_at"],
                    updated_at=row["updated_at"],
                )
                for row in rows
            ]

            return proxies, total

    @staticmethod
    async def update(
        proxy_id: str,
        name: str | None = None,
        proxy_type: str | None = None,
        host: str | None = None,
        port: int | None = None,
        username: str | None = None,
        password: str | None = None,
        group_name: str | None = None,
        tags: list[str] | None = None,
    ) -> Proxy | None:
        """Update a proxy."""
        async with get_db() as db:
            # Build update query
            updates = []
            params: list = []

            if name is not None:
                updates.append("name = ?")
                params.append(name)
            if proxy_type is not None:
                updates.append("type = ?")
                params.append(proxy_type)
            if host is not None:
                updates.append("host = ?")
                params.append(host)
            if port is not None:
                updates.append("port = ?")
                params.append(port)
            if username is not None:
                updates.append("username = ?")
                params.append(username)
            if password is not None:
                updates.append("password = ?")
                params.append(password)
            if group_name is not None:
                updates.append("group_name = ?")
                params.append(group_name)
            if tags is not None:
                updates.append("tags_json = ?")
                params.append(json.dumps(tags))

            if not updates:
                return await ProxyRepository.get_by_id(proxy_id)

            # Add updated_at
            updates.append("updated_at = ?")
            params.append(int(datetime.utcnow().timestamp()))

            params.append(proxy_id)

            await db.execute(
                f"UPDATE proxies SET {', '.join(updates)} WHERE id = ?",
                params,
            )
            await db.commit()

            logger.info("proxy_updated", proxy_id=proxy_id)

        return await ProxyRepository.get_by_id(proxy_id)

    @staticmethod
    async def update_test_result(
        proxy_id: str,
        test_result: str,
    ) -> bool:
        """Update proxy test result."""
        async with get_db() as db:
            now = int(datetime.utcnow().timestamp())

            cursor = await db.execute(
                """
                UPDATE proxies
                SET last_tested = ?, last_test_result = ?, updated_at = ?
                WHERE id = ?
                """,
                (now, test_result, now, proxy_id),
            )
            await db.commit()

            return cursor.rowcount > 0

    @staticmethod
    async def delete(proxy_id: str) -> bool:
        """Delete a proxy."""
        async with get_db() as db:
            cursor = await db.execute(
                "DELETE FROM proxies WHERE id = ?",
                (proxy_id,),
            )
            await db.commit()

            deleted = cursor.rowcount > 0
            if deleted:
                logger.info("proxy_deleted", proxy_id=proxy_id)

            return deleted
