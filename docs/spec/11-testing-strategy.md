# 11. Testing Strategy

## 11.1 Test Levels

| Level | Location | Purpose | Runner |
|-------|----------|---------|--------|
| Unit | `tests/unit/` | Individual functions | pytest |
| Integration | `tests/integration/` | API + database | pytest + TestClient |
| E2E | `tests/e2e/` | Full flows with browser | pytest + Playwright |

---

## 11.2 Test Structure

```
tests/
├── conftest.py              # Shared fixtures
├── unit/
│   ├── test_health.py       # Health endpoint tests
│   ├── test_migrations.py   # Migration system tests
│   ├── test_anti_detect.py  # Anti-detection logic tests
│   └── test_anti_detect_api.py
├── integration/
│   ├── test_profiles_api.py # Profile CRUD tests
│   └── test_anti_detect_injection.py
└── e2e/
    └── test_full_flow.py    # Complete user flows
```

---

## 11.3 Key Test Scenarios

### M0 Tests
- Health endpoint returns healthy status
- Detailed health shows component status
- Migrations apply on startup
- Schema version tracks correctly

### M1 Tests
- Create profile with valid data
- List profiles with pagination
- Update profile metadata
- Delete profile
- Start profile launches browser
- Stop profile closes browser
- Lock prevents concurrent starts

### M2 Tests
- Export storage-state from running profile
- Import storage-state creates profile
- Restore session applies state on start
- Cookie import/export round-trip
- Bookmark CRUD operations
- Extension pack attach/detach
- Bulk create via JSON
- Bulk create via CSV

### M3 Tests
- Create anti-detection policy
- Apply preset configuration
- Validate configuration
- Generate injection script
- Test script injection
- Verify fingerprint consistency

---

## 11.4 Running Tests

```bash
# All tests
pytest tests/ -v

# Unit tests only
pytest tests/unit -v

# Integration tests only
pytest tests/integration -v

# E2E tests (requires display)
pytest tests/e2e -v

# With coverage
pytest tests/ --cov=src --cov-report=html

# Specific markers
pytest -m "unit" -v
pytest -m "integration" -v
```

---

## 11.5 Fixtures

### Database Fixture
```python
@pytest.fixture
async def db():
    """Fresh database for each test."""
    # Creates in-memory or temp database
    # Runs migrations
    # Yields connection
    # Cleans up after test
```

### Test Client Fixture
```python
@pytest.fixture
async def client(db):
    """FastAPI test client."""
    app = create_app()
    async with AsyncClient(app=app) as client:
        yield client
```

### Profile Fixture
```python
@pytest.fixture
async def profile(db):
    """Pre-created test profile."""
    return await ProfileRepository.create(
        name="Test Profile",
        user_data_dir=temp_dir,
    )
```

---

## 11.6 Coverage Targets

| Module | Target |
|--------|--------|
| `src/api/routes/` | 80% |
| `src/db/` | 90% |
| `src/core/` | 85% |
| `src/anti_detect/` | 80% |
| Overall | 75% |

---

## 11.7 CI Integration

Tests run on every push via GitHub Actions:

```yaml
- name: Run unit tests
  run: pytest tests/unit -v

- name: Run integration tests
  run: pytest tests/integration -v
```

E2E tests run on self-hosted Windows runner:

```yaml
runs-on: [self-hosted, windows, x64, lab-vm]
steps:
  - name: Run E2E tests
    run: pytest tests/e2e -v
```

---

## 11.8 Test Data

### Fixtures Location
- `tests/fixtures/` - Static test data
- `tests/fixtures/cookies/` - Sample cookie files
- `tests/fixtures/profiles/` - Sample profile configs

### Sample Data
```python
SAMPLE_PROFILE = {
    "name": "Test Profile",
    "group_name": "Test Group",
    "tags": ["test", "sample"],
}

SAMPLE_COOKIE = {
    "name": "session_id",
    "value": "test123",
    "domain": ".example.com",
    "path": "/",
}
```
