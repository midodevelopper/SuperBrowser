# Contributing Guide

## Development Environment Setup

### Prerequisites

- Python 3.11
- Git
- PowerShell (Windows)
- VS Code or PyCharm (recommended)

### Initial Setup

```powershell
# Clone repository
git clone https://github.com/your-org/super-browser.git
cd super-browser

# Create virtual environment
python -m venv venv
.\venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Install dev dependencies
pip install -r requirements-dev.txt  # if exists

# Install Playwright
python -m playwright install chromium

# Set environment variable
$env:SB_DEV_TOKEN = "dev-token-for-testing"
```

---

## Project Structure

```
super-browser/
├── src/
│   ├── api/              # FastAPI routes and schemas
│   ├── core/             # Business logic
│   ├── db/               # Database and migrations
│   ├── anti_detect/      # Anti-detection module
│   └── native/           # Native component clients
├── tests/
│   ├── unit/             # Unit tests
│   ├── integration/      # Integration tests
│   └── e2e/              # End-to-end tests
├── native/               # Rust/Go native components
├── docs/                 # Documentation
└── install/              # Packaging files
```

---

## Running the Engine

### Development Mode (with auto-reload)

```powershell
python -m uvicorn src.api.main:app --reload --port 8000
```

### Production Mode

```powershell
python -m uvicorn src.api.main:app --host 127.0.0.1 --port 8000
```

---

## Code Style

### Linting

We use `ruff` for linting:

```powershell
# Check for issues
ruff check src/

# Auto-fix issues
ruff check src/ --fix
```

### Formatting

```powershell
ruff format src/
```

### Type Hints

Use type hints for all public functions:

```python
def create_profile(name: str, tags: list[str] | None = None) -> Profile:
    ...
```

---

## Testing

### Run All Tests

```powershell
pytest tests/ -v
```

### Run Specific Test Types

```powershell
# Unit tests only
pytest tests/unit -v

# Integration tests
pytest tests/integration -v

# E2E tests (requires running engine)
pytest tests/e2e -v
```

### With Coverage

```powershell
pytest tests/ --cov=src --cov-report=html
# Open htmlcov/index.html in browser
```

### Writing Tests

- Place unit tests in `tests/unit/`
- Place integration tests in `tests/integration/`
- Use fixtures from `tests/conftest.py`
- Name test files `test_*.py`
- Name test functions `test_*`

Example:
```python
# tests/unit/test_profiles.py
import pytest
from src.core.profiles import ProfileManager

def test_create_profile():
    manager = ProfileManager()
    profile = manager.create("Test Profile")
    assert profile.name == "Test Profile"
```

---

## Adding Features

### New API Endpoint

1. Create/update route in `src/api/routes/`
2. Add schemas in `src/api/schemas/`
3. Implement logic in `src/core/`
4. Add tests
5. Update OpenAPI documentation if needed

### New Database Table

1. Create migration file in `src/db/migrations/`
2. Add repository in `src/db/repositories/`
3. Update models if needed
4. Add tests

### New Anti-Detection Technique

1. Add JavaScript template in `src/anti_detect/templates/`
2. Update generator in `src/anti_detect/generator.py`
3. Add technique to presets if applicable
4. Add tests

---

## Database Migrations

### Create New Migration

Add a new `.sql` file in `src/db/migrations/`:

```sql
-- 0014_create_new_table.sql
-- UP
CREATE TABLE new_table (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL
);

-- DOWN
DROP TABLE new_table;
```

### Run Migrations

Migrations run automatically on engine startup, or manually:

```powershell
python -m src.db.migrations
```

---

## Git Workflow

### Branch Naming

- `feature/description` - New features
- `fix/description` - Bug fixes
- `docs/description` - Documentation
- `refactor/description` - Code refactoring

### Commit Messages

Use conventional commits:

```
feat: add cookie export endpoint
fix: resolve lock file race condition
docs: update installation guide
test: add profile CRUD tests
refactor: simplify migration runner
```

### Pull Requests

1. Create feature branch from `main`
2. Make changes and commit
3. Push branch
4. Open PR with description
5. Ensure CI passes
6. Request review

---

## Pre-Commit Checklist

- [ ] Code passes linting: `ruff check src/`
- [ ] Tests pass: `pytest tests/`
- [ ] No debug code left (print statements, etc.)
- [ ] No hardcoded secrets
- [ ] Documentation updated if API changed
- [ ] Commit message follows convention

---

## Architecture Notes

### Async/Await

All database and Playwright operations use async:

```python
async def get_profile(profile_id: str) -> Profile:
    async with get_db() as db:
        return await db.fetch_one(...)
```

### Dependency Injection

FastAPI dependencies for common resources:

```python
from fastapi import Depends
from src.db.connection import get_db

@router.get("/profiles")
async def list_profiles(db = Depends(get_db)):
    ...
```

### Error Handling

Use custom exceptions:

```python
from src.core.exceptions import ProfileNotFoundError

raise ProfileNotFoundError(profile_id=id)
```

---

## Getting Help

- Check existing documentation in `docs/`
- Review ADRs for architectural decisions: `docs/adr/`
- Open an issue for bugs or questions

