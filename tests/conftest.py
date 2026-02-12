"""
Pytest Configuration and Fixtures

Provides shared fixtures for unit, integration, and e2e tests.
"""

import asyncio
import os
import sys
import tempfile
from pathlib import Path
from typing import AsyncGenerator, Generator

import pytest
import pytest_asyncio
from fastapi.testclient import TestClient
from httpx import AsyncClient, ASGITransport

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))


# ============================================================================
# Event Loop Configuration
# ============================================================================


@pytest.fixture(scope="session")
def event_loop() -> Generator[asyncio.AbstractEventLoop, None, None]:
    """Create an event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


# ============================================================================
# Temporary Directory Fixtures
# ============================================================================


@pytest.fixture
def temp_dir() -> Generator[Path, None, None]:
    """Provide a temporary directory for tests."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture
def mock_data_dir(temp_dir: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """
    Mock the data directory to use a temporary location.

    This prevents tests from modifying the real database.
    """
    data_dir = temp_dir / "superbrowser" / "data"
    data_dir.mkdir(parents=True, exist_ok=True)

    # Mock environment variable for Windows
    if sys.platform == "win32":
        monkeypatch.setenv("ProgramData", str(temp_dir))
    else:
        # For non-Windows development
        monkeypatch.setenv("HOME", str(temp_dir))

    return data_dir


# ============================================================================
# FastAPI Test Client Fixtures
# ============================================================================


@pytest.fixture
def app():
    """Create a test FastAPI application instance."""
    from src.api.main import create_app

    return create_app()


# Default dev token for testing (matches DEV_TOKEN in src/api/main.py)
TEST_AUTH_TOKEN = os.environ.get("SB_DEV_TOKEN", "local-token-placeholder")


@pytest.fixture
def client(app) -> Generator[TestClient, None, None]:
    """Provide a synchronous test client with authentication."""
    with TestClient(app) as client:
        # Add auth token to all requests by default
        client.headers["X-Local-Token"] = TEST_AUTH_TOKEN
        yield client


@pytest.fixture
def unauthenticated_client(app) -> Generator[TestClient, None, None]:
    """Provide a synchronous test client without authentication."""
    with TestClient(app) as client:
        yield client


@pytest_asyncio.fixture
async def async_client(app) -> AsyncGenerator[AsyncClient, None]:
    """Provide an asynchronous test client with authentication."""
    transport = ASGITransport(app=app)
    async with AsyncClient(
        transport=transport,
        base_url="http://test",
        headers={"X-Local-Token": TEST_AUTH_TOKEN}
    ) as client:
        yield client


# ============================================================================
# Database Fixtures
# ============================================================================


@pytest_asyncio.fixture
async def test_db(mock_data_dir: Path) -> AsyncGenerator[Path, None]:
    """
    Provide a test database with migrations applied.

    Returns the path to the database file.
    """
    from src.db.migration_runner import run_migrations
    from src.db.repository import close_connection, get_db_path

    # Run migrations to set up schema
    await run_migrations()

    db_path = get_db_path()
    yield db_path

    # Cleanup
    await close_connection()


# ============================================================================
# Markers
# ============================================================================


def pytest_configure(config: pytest.Config) -> None:
    """Configure pytest markers."""
    config.addinivalue_line("markers", "unit: Unit tests")
    config.addinivalue_line("markers", "integration: Integration tests")
    config.addinivalue_line("markers", "e2e: End-to-end tests")
    config.addinivalue_line(
        "markers", "selfhosted: Tests requiring self-hosted runner"
    )


# ============================================================================
# Skip Conditions
# ============================================================================


@pytest.fixture
def skip_if_not_windows() -> None:
    """Skip test if not running on Windows."""
    if sys.platform != "win32":
        pytest.skip("This test requires Windows")


@pytest.fixture
def skip_if_no_playwright() -> None:
    """Skip test if Playwright is not installed."""
    try:
        import playwright
    except ImportError:
        pytest.skip("This test requires Playwright")


# ============================================================================
# Seed Data Fixtures
# ============================================================================


FIXTURES_DIR = Path(__file__).parent / "fixtures"


@pytest.fixture(scope="session")
def seed_profiles() -> list[dict]:
    """Load seed profiles from fixtures."""
    import json
    path = FIXTURES_DIR / "seed_profiles.json"
    if path.exists():
        return json.loads(path.read_text())
    return []


@pytest.fixture(scope="session")
def seed_proxies() -> list[dict]:
    """Load seed proxies from fixtures."""
    import json
    path = FIXTURES_DIR / "seed_proxies.json"
    if path.exists():
        return json.loads(path.read_text())
    return []


@pytest.fixture(scope="session")
def seed_extensions() -> list[dict]:
    """Load seed extensions from fixtures."""
    import json
    path = FIXTURES_DIR / "seed_extensions.json"
    if path.exists():
        return json.loads(path.read_text())
    return []


@pytest.fixture(scope="session")
def seed_bookmarks() -> list[dict]:
    """Load seed bookmarks from fixtures."""
    import json
    path = FIXTURES_DIR / "seed_bookmarks.json"
    if path.exists():
        return json.loads(path.read_text())
    return []


@pytest_asyncio.fixture
async def test_profile(test_db: Path) -> AsyncGenerator[dict, None]:
    """
    Create a test profile for tests that need foreign key references.

    Returns the created profile dict.
    """
    from src.db.profile_repository import ProfileRepository

    profile = await ProfileRepository.create(
        name="Test Profile",
        group_name="test-group",
        tags=["test"],
        config={},
    )

    yield {"id": profile.id, "name": profile.name}

    # Cleanup
    try:
        await ProfileRepository.delete(profile.id)
    except Exception:
        pass


@pytest_asyncio.fixture
async def seeded_db(test_db: Path, seed_profiles: list[dict]) -> AsyncGenerator[Path, None]:
    """
    Provide a test database seeded with test data.

    Seeds the database with test profiles before each test,
    and cleans up after.
    """
    from src.db.repository import ProfileRepository

    # Insert seed profiles
    created_ids = []
    for profile_data in seed_profiles:
        try:
            profile = await ProfileRepository.create(
                name=profile_data["name"],
                group_name=profile_data.get("group_name"),
                tags=profile_data.get("tags", []),
                config_json=profile_data.get("config_json", {}),
                engine_type=profile_data.get("engine_type", "chromium"),
            )
            created_ids.append(profile["id"])
        except Exception:
            # Skip if profile already exists
            pass

    yield test_db

    # Cleanup - delete test profiles
    for profile_id in created_ids:
        try:
            await ProfileRepository.delete(profile_id)
        except Exception:
            pass
