"""
Database Repository

Provides database connection management and basic CRUD operations.
Uses aiosqlite for async SQLite access.
"""

import os
import sys
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, AsyncGenerator

import aiosqlite
import structlog

logger = structlog.get_logger(__name__)

# Database connection instance (singleton for the application)
_db_connection: aiosqlite.Connection | None = None


def get_db_path() -> Path:
    """
    Get the database file path.

    Uses %ProgramData%\\SuperBrowser\\data\\superbrowser.sqlite on Windows,
    or ~/.superbrowser/data/superbrowser.sqlite on other platforms.

    Returns:
        Path: Database file path
    """
    if sys.platform == "win32":
        program_data = os.environ.get("ProgramData", "C:\\ProgramData")
        db_dir = Path(program_data) / "SuperBrowser" / "data"
    else:
        # Development fallback for non-Windows
        db_dir = Path.home() / ".superbrowser" / "data"

    db_dir.mkdir(parents=True, exist_ok=True)
    return db_dir / "superbrowser.sqlite"


async def get_connection() -> aiosqlite.Connection:
    """
    Get the database connection (creates if not exists).

    Returns:
        aiosqlite.Connection: Database connection
    """
    global _db_connection

    if _db_connection is None:
        db_path = get_db_path()
        _db_connection = await aiosqlite.connect(str(db_path))
        _db_connection.row_factory = aiosqlite.Row

        # Enable foreign keys
        await _db_connection.execute("PRAGMA foreign_keys = ON")

        logger.info("database_connected", path=str(db_path))

    return _db_connection


async def close_connection() -> None:
    """Close the database connection."""
    global _db_connection

    if _db_connection is not None:
        await _db_connection.close()
        _db_connection = None
        logger.info("database_disconnected")


@asynccontextmanager
async def get_db() -> AsyncGenerator[aiosqlite.Connection, None]:
    """
    Context manager for database operations.

    Yields:
        aiosqlite.Connection: Database connection
    """
    conn = await get_connection()
    try:
        yield conn
    finally:
        # Connection is kept open (singleton pattern)
        pass


async def get_db_status() -> str:
    """
    Check database connection status.

    Returns:
        str: Connection status (connected, disconnected, error)
    """
    try:
        conn = await get_connection()
        # Test with a simple query
        cursor = await conn.execute("SELECT 1")
        await cursor.fetchone()
        return "connected"
    except Exception as e:
        logger.error("database_status_check_failed", error=str(e))
        return "error"


async def get_schema_version() -> int:
    """
    Get the current schema version from settings.

    Returns:
        int: Current schema version (0 if not set)
    """
    try:
        async with get_db() as conn:
            cursor = await conn.execute(
                "SELECT value FROM settings WHERE key = 'schema_version'"
            )
            row = await cursor.fetchone()
            if row:
                return int(row["value"])
            return 0
    except Exception:
        # Table might not exist yet
        return 0


async def set_schema_version(version: int) -> None:
    """
    Set the schema version in settings.

    Args:
        version: New schema version number
    """
    async with get_db() as conn:
        await conn.execute(
            """
            INSERT OR REPLACE INTO settings (key, value)
            VALUES ('schema_version', ?)
            """,
            (str(version),),
        )
        await conn.commit()


# ============================================================================
# Generic CRUD Helpers
# ============================================================================


async def execute_query(
    query: str,
    params: tuple[Any, ...] | None = None,
) -> list[dict[str, Any]]:
    """
    Execute a SELECT query and return results as list of dicts.

    Args:
        query: SQL query string
        params: Query parameters

    Returns:
        list: Query results as dictionaries
    """
    async with get_db() as conn:
        cursor = await conn.execute(query, params or ())
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]


async def execute_write(
    query: str,
    params: tuple[Any, ...] | None = None,
) -> int:
    """
    Execute an INSERT/UPDATE/DELETE query.

    Args:
        query: SQL query string
        params: Query parameters

    Returns:
        int: Number of affected rows
    """
    async with get_db() as conn:
        cursor = await conn.execute(query, params or ())
        await conn.commit()
        return cursor.rowcount


async def execute_insert(
    query: str,
    params: tuple[Any, ...] | None = None,
) -> str | int:
    """
    Execute an INSERT query and return the last row ID.

    Args:
        query: SQL INSERT query
        params: Query parameters

    Returns:
        Last inserted row ID
    """
    async with get_db() as conn:
        cursor = await conn.execute(query, params or ())
        await conn.commit()
        return cursor.lastrowid


async def execute_many(
    query: str,
    params_list: list[tuple[Any, ...]],
) -> int:
    """
    Execute a query with multiple parameter sets in a single transaction.

    This is much more efficient than calling execute_insert/execute_write
    multiple times as it only commits once at the end.

    Args:
        query: SQL query string (INSERT, UPDATE, or DELETE)
        params_list: List of parameter tuples

    Returns:
        int: Total number of affected rows
    """
    if not params_list:
        return 0

    async with get_db() as conn:
        cursor = await conn.executemany(query, params_list)
        await conn.commit()
        return cursor.rowcount
