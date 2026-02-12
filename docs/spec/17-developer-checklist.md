# 17. Developer Checklist

## 17.1 Environment Setup

- [ ] Install Python 3.11
- [ ] Create virtual environment: `python -m venv venv`
- [ ] Activate venv: `.\venv\Scripts\activate`
- [ ] Install dependencies: `pip install -r requirements.txt`
- [ ] Install Playwright: `python -m playwright install chromium`
- [ ] Copy `.env.example` to `.env` (if exists)
- [ ] Set `SB_DEV_TOKEN` environment variable

---

## 17.2 Running the Engine

### Development Mode
```powershell
# From project root
python -m uvicorn src.api.main:app --reload --port 8000
```

### Production Mode
```powershell
python -m uvicorn src.api.main:app --host 127.0.0.1 --port 8000
```

### Verify Running
```powershell
curl http://127.0.0.1:8000/api/v1/health
# Should return: {"status": "healthy"}
```

---

## 17.3 Running Tests

```powershell
# All tests
pytest tests/ -v

# Unit tests only
pytest tests/unit -v

# Integration tests
pytest tests/integration -v

# E2E tests (requires running engine)
pytest tests/e2e -v

# With coverage
pytest tests/ --cov=src --cov-report=html
```

---

## 17.4 Code Quality

```powershell
# Lint with ruff
ruff check src/

# Format check
ruff format --check src/

# Type checking (if configured)
mypy src/
```

---

## 17.5 Database Operations

### View current schema version
```powershell
python -c "from src.db.connection import get_schema_version; print(get_schema_version())"
```

### Run migrations manually
```powershell
python -m src.db.migrations
```

### Reset database (development only)
```powershell
Remove-Item data/superbrowser.sqlite
python -m src.db.migrations
```

---

## 17.6 Building

### PyInstaller Build
```powershell
pip install pyinstaller
pyinstaller --noconfirm install/pyinstaller.spec
# Output: dist/super-browser/
```

### Installer Build (requires Inno Setup)
```powershell
iscc install/installer.iss
# Output: dist/SuperBrowser-Setup.exe
```

---

## 17.7 API Development

### View OpenAPI docs
1. Start engine
2. Open browser: `http://127.0.0.1:8000/api/v1/docs`

### Test endpoint manually
```powershell
$headers = @{"X-Local-Token" = "your-token"}
Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/v1/profiles" -Headers $headers
```

---

## 17.8 Adding New Features

1. **New endpoint:**
   - Add route in `src/api/routes/`
   - Add schema in `src/api/schemas/`
   - Add tests in `tests/`
   - Update OpenAPI if needed

2. **New database table:**
   - Create migration in `src/db/migrations/`
   - Add repository in `src/db/repositories/`
   - Add tests

3. **New anti-detection technique:**
   - Add template in `src/anti_detect/templates/`
   - Update generator in `src/anti_detect/generator.py`
   - Add tests

---

## 17.9 Troubleshooting

### Common Issues

| Issue | Solution |
|-------|----------|
| Port 8000 in use | Kill existing process or use different port |
| Database locked | Stop other engine instances |
| Playwright not installed | Run `python -m playwright install` |
| Import errors | Ensure venv activated and deps installed |

### Log Locations (Development)
- Engine logs: Console output (stdout)
- Database: `data/superbrowser.sqlite`

---

## 17.10 Pre-Commit Checklist

- [ ] Tests pass: `pytest tests/`
- [ ] Linting passes: `ruff check src/`
- [ ] No debug code left
- [ ] No hardcoded secrets
- [ ] Migrations tested
- [ ] Documentation updated if API changed

