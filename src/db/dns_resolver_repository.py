"""
DNS Resolver Repository

Database operations for DNS resolver configuration management.
M4 milestone implementation.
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
class DNSResolver:
    """DNS resolver configuration model."""

    id: str
    name: str
    resolver_config: dict[str, Any] | None
    created_at: int


class DNSResolverRepository:
    """Repository for DNS resolver database operations."""

    @staticmethod
    async def create(
        name: str,
        resolver_config: dict[str, Any] | None = None,
    ) -> DNSResolver:
        """
        Create a new DNS resolver configuration.

        Args:
            name: Resolver name (e.g., "Cloudflare DoH", "Google DoH")
            resolver_config: Configuration including type, servers, options

        Returns:
            Created DNSResolver object

        Example resolver_config:
            {
                "type": "doh",
                "servers": ["https://cloudflare-dns.com/dns-query"],
                "bootstrap": ["1.1.1.1", "1.0.0.1"],
                "options": {"validate_dnssec": true}
            }
        """
        async with get_db() as db:
            resolver_id = str(uuid.uuid4())
            now = int(datetime.utcnow().timestamp())
            resolver_json = json.dumps(resolver_config) if resolver_config else None

            await db.execute(
                """
                INSERT INTO dns_resolvers (id, name, resolver_json, created_at)
                VALUES (?, ?, ?, ?)
                """,
                (resolver_id, name, resolver_json, now),
            )
            await db.commit()

            logger.info(
                "dns_resolver_created",
                resolver_id=resolver_id,
                name=name,
            )

            return DNSResolver(
                id=resolver_id,
                name=name,
                resolver_config=resolver_config,
                created_at=now,
            )

    @staticmethod
    async def get_by_id(resolver_id: str) -> DNSResolver | None:
        """Get a DNS resolver by ID."""
        async with get_db() as db:
            cursor = await db.execute(
                "SELECT * FROM dns_resolvers WHERE id = ?",
                (resolver_id,),
            )
            row = await cursor.fetchone()

            if not row:
                return None

            return DNSResolver(
                id=row["id"],
                name=row["name"],
                resolver_config=json.loads(row["resolver_json"]) if row["resolver_json"] else None,
                created_at=row["created_at"],
            )

    @staticmethod
    async def get_by_name(name: str) -> DNSResolver | None:
        """Get a DNS resolver by name."""
        async with get_db() as db:
            cursor = await db.execute(
                "SELECT * FROM dns_resolvers WHERE name = ?",
                (name,),
            )
            row = await cursor.fetchone()

            if not row:
                return None

            return DNSResolver(
                id=row["id"],
                name=row["name"],
                resolver_config=json.loads(row["resolver_json"]) if row["resolver_json"] else None,
                created_at=row["created_at"],
            )

    @staticmethod
    async def get_all(
        limit: int = 100,
        offset: int = 0,
    ) -> tuple[list[DNSResolver], int]:
        """
        Get all DNS resolvers.

        Args:
            limit: Maximum items
            offset: Skip items

        Returns:
            Tuple of (resolvers list, total count)
        """
        async with get_db() as db:
            # Get total count
            cursor = await db.execute(
                "SELECT COUNT(*) as count FROM dns_resolvers",
            )
            row = await cursor.fetchone()
            total = row["count"]

            # Get resolvers
            cursor = await db.execute(
                """
                SELECT * FROM dns_resolvers
                ORDER BY name
                LIMIT ? OFFSET ?
                """,
                (limit, offset),
            )
            rows = await cursor.fetchall()

            resolvers = [
                DNSResolver(
                    id=row["id"],
                    name=row["name"],
                    resolver_config=json.loads(row["resolver_json"]) if row["resolver_json"] else None,
                    created_at=row["created_at"],
                )
                for row in rows
            ]

            return resolvers, total

    @staticmethod
    async def update(
        resolver_id: str,
        name: str | None = None,
        resolver_config: dict[str, Any] | None = None,
    ) -> DNSResolver | None:
        """Update a DNS resolver."""
        async with get_db() as db:
            # Build update query
            updates = []
            params: list = []

            if name is not None:
                updates.append("name = ?")
                params.append(name)
            if resolver_config is not None:
                updates.append("resolver_json = ?")
                params.append(json.dumps(resolver_config))

            if not updates:
                return await DNSResolverRepository.get_by_id(resolver_id)

            params.append(resolver_id)

            await db.execute(
                f"UPDATE dns_resolvers SET {', '.join(updates)} WHERE id = ?",
                params,
            )
            await db.commit()

            logger.info("dns_resolver_updated", resolver_id=resolver_id)

        return await DNSResolverRepository.get_by_id(resolver_id)

    @staticmethod
    async def delete(resolver_id: str) -> bool:
        """Delete a DNS resolver."""
        async with get_db() as db:
            cursor = await db.execute(
                "DELETE FROM dns_resolvers WHERE id = ?",
                (resolver_id,),
            )
            await db.commit()

            deleted = cursor.rowcount > 0
            if deleted:
                logger.info("dns_resolver_deleted", resolver_id=resolver_id)

            return deleted
