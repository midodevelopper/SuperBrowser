# 5. Project Structure

## 5.1 Repository Tree

```
super-browser/
├── src/
│   ├── api/
│   │   ├── main.py                 # FastAPI app entry
│   │   ├── routes/
│   │   │   ├── profiles.py         # Profile CRUD endpoints
│   │   │   ├── sessions.py         # Session management
│   │   │   ├── bookmarks.py        # Bookmark operations
│   │   │   ├── extensions.py       # Extension pack management
│   │   │   ├── anti_detect.py      # Anti-detection policies
│   │   │   ├── logs.py             # Log queries
│   │   │   ├── health.py           # Health endpoints
│   │   │   ├── tls_profiles.py     # TLS profile management
│   │   │   ├── dns_resolvers.py    # DNS resolver config
│   │   │   ├── native_shim.py      # NativeShim control
│   │   │   └── os_helper.py        # OSHelper control
│   │   └── schemas/
│   │       └── profiles.py         # Pydantic schemas
│   │
│   ├── engine/
│   │   └── controller.py           # Lifecycle management
│   │
│   ├── core/
│   │   ├── playwright_manager.py   # Browser context management
│   │   └── lock_manager.py         # File-based locking
│   │
│   ├── anti_detect/
│   │   ├── presets.py              # QA/Balanced/Aggressive
│   │   ├── script_generator.py     # JS code generation
│   │   ├── seed_manager.py         # Deterministic RNG
│   │   ├── validator.py            # Config validation
│   │   └── templates/              # JS injection templates
│   │       ├── canvas.js
│   │       ├── webgl.js
│   │       ├── audio.js
│   │       ├── navigator.js
│   │       ├── clientrects.js
│   │       ├── fonts.js
│   │       ├── media.js
│   │       └── webrtc.js
│   │
│   ├── db/
│   │   ├── models.py               # Data models
│   │   ├── repository.py           # Base repository
│   │   ├── migration_runner.py     # Migration system
│   │   ├── migrations/             # SQL migrations (0001-0013)
│   │   └── *_repository.py         # Entity repositories
│   │
│   ├── native_client/
│   │   ├── shim_client.py          # NativeShim HTTP client
│   │   └── os_helper_client.py     # OSHelper subprocess wrapper
│   │
│   ├── cli/
│   │   └── sb.py                   # CLI entry point
│   │
│   ├── logging/
│   │   └── logger.py               # Structured logging setup
│   │
│   ├── storage/                    # Export management
│   └── utils/                      # Shared utilities
│
├── native/
│   ├── network-shim/               # NativeShim (Rust)
│   │   ├── Cargo.toml
│   │   └── src/
│   └── os-helper/                  # OSHelper (Go)
│       ├── go.mod
│       ├── src/
│       └── scripts/                # PowerShell scripts
│
├── tests/
│   ├── unit/                       # Unit tests
│   ├── integration/                # Integration tests
│   └── e2e/                        # End-to-end tests
│
├── packaging/
│   ├── superbrowser.spec           # PyInstaller spec
│   ├── installer.iss               # Inno Setup script
│   └── build.py                    # Build automation
│
├── docs/                           # Documentation
├── scripts/                        # Utility scripts
├── .github/workflows/              # CI/CD pipelines
│
├── pyproject.toml                  # Project configuration
├── requirements.txt                # Python dependencies
└── README.md                       # Project overview
```

---

## 5.2 Naming Conventions

| Element | Convention | Example |
|---------|------------|---------|
| Python files | snake_case | `profile_repository.py` |
| Python classes | PascalCase | `ProfileRepository` |
| Python functions | snake_case | `create_profile()` |
| Database tables | snake_case (plural) | `profiles`, `run_instances` |
| API endpoints | kebab-case | `/api/v1/anti-detection/policies` |
| Environment vars | SCREAMING_SNAKE | `SB_DEV_TOKEN` |
| Migration files | `NNNN_description.sql` | `0001_create_settings.sql` |

---

## 5.3 Key Entry Points

| Entry Point | Path | Command |
|-------------|------|---------|
| API Server | `src/api/main.py` | `python -m uvicorn src.api.main:app` |
| CLI | `src/cli/sb.py` | `python -m src.cli.sb` |
| Tests | `tests/` | `pytest tests/` |

---

## 5.4 Configuration

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `SB_DEV_TOKEN` | `local-token-placeholder` | API authentication token |
| `SB_DB_PATH` | Platform default | Custom database path |
| `SB_LOG_LEVEL` | `INFO` | Logging verbosity |
| `SB_HOST` | `127.0.0.1` | Server bind address |
| `SB_PORT` | `8000` | Server port |

### Database Paths

| Platform | Path |
|----------|------|
| Windows | `%ProgramData%\SuperBrowser\data\superbrowser.sqlite` |
| Development | `~/.superbrowser/data/superbrowser.sqlite` |
