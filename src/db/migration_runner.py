"""
Database Migration Runner

Manages SQLite database migrations with automatic backup functionality.
Migrations are numbered SQL files in the migrations/ directory.
"""

import os
import re
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import NamedTuple

import aiosqlite
import structlog

from src.db.repository import get_db_path, get_connection, get_schema_version, set_schema_version

logger = structlog.get_logger(__name__)


class MigrationFile(NamedTuple):
    """Migration file metadata."""

    version: int
    name: str
    path: Path


def get_migrations_dir() -> Path:
    """
    Get the migrations directory path.

    Returns:
        Path: Migrations directory
    """
    # When running from source
    source_dir = Path(__file__).parent / "migrations"
    if source_dir.exists():
        return source_dir

    # When running from packaged application
    if getattr(sys, "frozen", False):
        # Running as compiled executable
        app_dir = Path(sys.executable).parent
        migrations_dir = app_dir / "migrations"
        if migrations_dir.exists():
            return migrations_dir

    return source_dir


def get_backup_dir() -> Path:
    """
    Get the backup directory path.

    Uses %ProgramData%\\SuperBrowser\\data\\backups on Windows,
    or ~/.superbrowser/data/backups on other platforms.

    Returns:
        Path: Backup directory
    """
    if sys.platform == "win32":
        program_data = os.environ.get("ProgramData", "C:\\ProgramData")
        backup_dir = Path(program_data) / "SuperBrowser" / "data" / "backups"
    else:
        backup_dir = Path.home() / ".superbrowser" / "data" / "backups"

    backup_dir.mkdir(parents=True, exist_ok=True)
    return backup_dir


def discover_migrations() -> list[MigrationFile]:
    """
    Discover all migration files in the migrations directory.

    Migration files must be named with format: NNNN_description.sql
    where NNNN is a 4-digit version number.

    Returns:
        list: Sorted list of MigrationFile objects
    """
    migrations_dir = get_migrations_dir()

    if not migrations_dir.exists():
        logger.warning("migrations_directory_not_found", path=str(migrations_dir))
        return []

    migrations = []
    pattern = re.compile(r"^(\d{4})_(.+)\.sql$")

    for file_path in migrations_dir.glob("*.sql"):
        match = pattern.match(file_path.name)
        if match:
            version = int(match.group(1))
            name = match.group(2)
            migrations.append(MigrationFile(version, name, file_path))

    # Sort by version number
    migrations.sort(key=lambda m: m.version)

    return migrations


def create_backup(
    db_path: Path,
    migration_version: int,
    is_destructive: bool = False,
) -> Path | None:
    """
    Create a backup of the database before migration.

    Args:
        db_path: Path to the database file
        migration_version: Version of migration about to be applied
        is_destructive: Whether this is a destructive migration

    Returns:
        Path: Path to the backup file, or None if backup failed
    """
    if not db_path.exists():
        # No database to backup yet
        return None

    backup_dir = get_backup_dir()
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")

    if is_destructive:
        backup_name = f"superbrowser-{timestamp}-pre-destructive-{migration_version:04d}.sqlite"
    else:
        backup_name = f"superbrowser-{timestamp}-pre-migration-{migration_version:04d}.sqlite"

    backup_path = backup_dir / backup_name

    try:
        shutil.copy2(db_path, backup_path)
        logger.info(
            "migration_backup_created",
            backup_path=str(backup_path),
            migration_version=migration_version,
        )
        return backup_path
    except Exception as e:
        logger.error(
            "migration_backup_failed",
            error=str(e),
            migration_version=migration_version,
        )
        return None


def cleanup_old_backups(max_backups: int = 10) -> None:
    """
    Remove old backup files, keeping only the most recent ones.

    Args:
        max_backups: Maximum number of backups to keep (default: 10)
    """
    backup_dir = get_backup_dir()

    if not backup_dir.exists():
        return

    backups = sorted(
        backup_dir.glob("superbrowser-*.sqlite"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )

    # Remove backups beyond the limit
    for backup in backups[max_backups:]:
        try:
            backup.unlink()
            logger.info("old_backup_removed", path=str(backup))
        except Exception as e:
            logger.warning("backup_removal_failed", path=str(backup), error=str(e))


def extract_up_migration(sql_content: str) -> str:
    """
    Extract the UP migration SQL from a migration file.

    Migration files may contain both UP and DOWN sections.
    The UP section is everything before '-- DOWN migration:' comment.

    Args:
        sql_content: Full SQL file content

    Returns:
        str: UP migration SQL only
    """
    # Split on DOWN marker and take the UP part
    down_marker = "-- DOWN migration:"
    if down_marker in sql_content:
        return sql_content.split(down_marker)[0].strip()
    return sql_content.strip()


async def apply_migration(
    conn: aiosqlite.Connection,
    migration: MigrationFile,
) -> bool:
    """
    Apply a single migration to the database.

    Args:
        conn: Database connection
        migration: Migration file to apply

    Returns:
        bool: True if successful, False otherwise
    """
    try:
        # Read migration SQL
        sql_content = migration.path.read_text(encoding="utf-8")
        up_sql = extract_up_migration(sql_content)

        # Execute the migration
        await conn.executescript(up_sql)

        logger.info(
            "migration_applied",
            version=migration.version,
            name=migration.name,
        )
        return True

    except Exception as e:
        logger.error(
            "migration_failed",
            version=migration.version,
            name=migration.name,
            error=str(e),
        )
        return False


async def run_migrations(
    target_version: int | None = None,
    allow_destructive: bool = False,
) -> tuple[int, int]:
    """
    Run all pending database migrations.

    Creates automatic backup before applying any migrations.

    Args:
        target_version: Optional target version (applies all if None)
        allow_destructive: Allow migrations that DROP columns/tables

    Returns:
        tuple: (starting_version, ending_version)
    """
    db_path = get_db_path()
    conn = await get_connection()

    # Get current schema version
    current_version = await get_schema_version()
    logger.info("migration_check_starting", current_version=current_version)

    # Discover available migrations
    migrations = discover_migrations()

    if not migrations:
        logger.info("no_migrations_found")
        return (current_version, current_version)

    # Filter to pending migrations
    pending = [m for m in migrations if m.version > current_version]

    if target_version is not None:
        pending = [m for m in pending if m.version <= target_version]

    if not pending:
        logger.info("no_pending_migrations", current_version=current_version)
        return (current_version, current_version)

    # Create backup before applying migrations
    backup_path = create_backup(
        db_path,
        pending[0].version,
        is_destructive=False,
    )

    if db_path.exists() and backup_path is None:
        logger.warning("proceeding_without_backup")

    # Apply migrations in order
    applied_count = 0
    final_version = current_version

    for migration in pending:
        success = await apply_migration(conn, migration)

        if success:
            applied_count += 1
            final_version = migration.version
            await set_schema_version(final_version)
        else:
            # Stop on first failure
            logger.error(
                "migration_stopped_on_failure",
                stopped_at=migration.version,
            )
            break

    # Cleanup old backups
    cleanup_old_backups()

    logger.info(
        "migrations_complete",
        applied=applied_count,
        starting_version=current_version,
        ending_version=final_version,
    )

    return (current_version, final_version)


async def get_migration_status() -> dict:
    """
    Get current migration status.

    Returns:
        dict: Status information including current version and pending migrations
    """
    current_version = await get_schema_version()
    migrations = discover_migrations()

    pending = [m for m in migrations if m.version > current_version]
    applied = [m for m in migrations if m.version <= current_version]

    return {
        "current_version": current_version,
        "latest_available": migrations[-1].version if migrations else 0,
        "applied_count": len(applied),
        "pending_count": len(pending),
        "pending_migrations": [
            {"version": m.version, "name": m.name} for m in pending
        ],
    }
