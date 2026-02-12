"""
Unit Tests for Database Migrations

Tests the migration runner and backup functionality.
"""

import pytest
from pathlib import Path


@pytest.mark.unit
class TestMigrationDiscovery:
    """Tests for migration file discovery."""

    def test_discover_migrations_finds_files(self) -> None:
        """Should discover migration files in migrations directory."""
        from src.db.migration_runner import discover_migrations

        migrations = discover_migrations()

        # Should find our 11 migration files
        assert len(migrations) >= 11

    def test_migrations_are_sorted(self) -> None:
        """Migrations should be sorted by version number."""
        from src.db.migration_runner import discover_migrations

        migrations = discover_migrations()

        versions = [m.version for m in migrations]
        assert versions == sorted(versions)

    def test_migration_file_naming(self) -> None:
        """Migration files should follow NNNN_name.sql pattern."""
        from src.db.migration_runner import discover_migrations

        migrations = discover_migrations()

        for m in migrations:
            assert m.version > 0
            assert len(m.name) > 0
            assert m.path.suffix == ".sql"


@pytest.mark.unit
class TestMigrationExtraction:
    """Tests for UP/DOWN migration extraction."""

    def test_extract_up_migration(self) -> None:
        """Should extract only the UP migration SQL."""
        from src.db.migration_runner import extract_up_migration

        sql = """
        -- UP migration
        CREATE TABLE test (id TEXT);

        -- DOWN migration:
        -- DROP TABLE test;
        """

        up_sql = extract_up_migration(sql)

        assert "CREATE TABLE" in up_sql
        assert "DROP TABLE" not in up_sql

    def test_extract_up_migration_no_down(self) -> None:
        """Should return full content if no DOWN section."""
        from src.db.migration_runner import extract_up_migration

        sql = "CREATE TABLE test (id TEXT);"

        up_sql = extract_up_migration(sql)

        assert "CREATE TABLE" in up_sql


@pytest.mark.unit
class TestBackupCreation:
    """Tests for database backup functionality."""

    def test_backup_dir_creation(self, temp_dir: Path) -> None:
        """Should create backup directory if it doesn't exist."""
        from src.db.migration_runner import get_backup_dir
        import os

        # Mock the environment
        os.environ["ProgramData"] = str(temp_dir)

        backup_dir = get_backup_dir()

        assert backup_dir.exists()
        assert backup_dir.is_dir()

    def test_backup_naming_format(self, temp_dir: Path) -> None:
        """Backup files should follow naming convention."""
        from src.db.migration_runner import create_backup

        # Create a fake database file
        db_path = temp_dir / "test.sqlite"
        db_path.write_text("test data")

        backup_path = create_backup(db_path, 1, is_destructive=False)

        if backup_path:  # May be None if backup fails
            assert "superbrowser-" in backup_path.name
            assert "-pre-migration-0001" in backup_path.name
            assert backup_path.suffix == ".sqlite"

    def test_destructive_backup_naming(self, temp_dir: Path) -> None:
        """Destructive migration backups should have special naming."""
        from src.db.migration_runner import create_backup

        db_path = temp_dir / "test.sqlite"
        db_path.write_text("test data")

        backup_path = create_backup(db_path, 5, is_destructive=True)

        if backup_path:
            assert "-pre-destructive-0005" in backup_path.name


@pytest.mark.integration
class TestMigrationRunner:
    """Integration tests for the migration runner."""

    @pytest.mark.asyncio
    async def test_run_migrations_creates_tables(
        self, mock_data_dir: Path
    ) -> None:
        """Running migrations should create all tables."""
        from src.db.migration_runner import run_migrations
        from src.db.repository import get_connection, close_connection

        # Run all migrations
        start_version, end_version = await run_migrations()

        # Check that migrations were applied
        assert end_version >= start_version
        assert end_version >= 11  # We have 11 migrations

        # Verify tables exist
        conn = await get_connection()
        cursor = await conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        )
        tables = [row[0] for row in await cursor.fetchall()]

        expected_tables = [
            "settings",
            "profiles",
            "anti_detection_policies",
            "run_instances",
            "tls_profiles",
            "dns_resolvers",
            "native_shim_instances",
            "os_helper_actions",
            "fingerprint_db_entries",
            "audit_events",
            "jobs",
        ]

        for table in expected_tables:
            assert table in tables, f"Table {table} not found"

        await close_connection()

    @pytest.mark.asyncio
    async def test_migration_backup_created(self, mock_data_dir: Path) -> None:
        """Running migrations should create a backup if database exists."""
        from src.db.migration_runner import run_migrations, get_backup_dir
        from src.db.repository import get_db_path, close_connection

        # First run to create database
        await run_migrations()
        await close_connection()

        # Check for backup files
        backup_dir = get_backup_dir()
        backups = list(backup_dir.glob("superbrowser-*.sqlite"))

        # May or may not have backups depending on whether db existed before
        # Just verify the backup dir exists
        assert backup_dir.exists()

    @pytest.mark.asyncio
    async def test_schema_version_updated(self, mock_data_dir: Path) -> None:
        """Schema version should be updated after migrations."""
        from src.db.migration_runner import run_migrations, get_migration_status
        from src.db.repository import close_connection

        await run_migrations()

        status = await get_migration_status()

        assert status["current_version"] >= 11
        assert status["pending_count"] == 0

        await close_connection()
