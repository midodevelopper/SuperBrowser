# 15. Open Questions Status

## 15.1 Blocking Questions (ALL ANSWERED ✓)

| # | Question | Answer | Status |
|---|----------|--------|--------|
| 1 | Python runtime version | **Python 3.11** | ✓ Locked |
| 2 | Install path preference | Binaries: `%ProgramFiles%\SuperBrowser\`, Data: `%ProgramData%\SuperBrowser\` | ✓ Locked |
| 3 | DB path | `%ProgramData%\SuperBrowser\data\superbrowser.sqlite` | ✓ Locked |
| 4 | Max concurrency | Default: 10, Hard max: 15 | ✓ Locked |
| 5 | NativeShim/OSHelper inclusion | **YES** for MVP | ✓ Locked |
| 6 | Code signing | Not required for lab VM; Yes for production (deferred) | ✓ Locked |
| 7 | Playwright browsers bundling | Post-install via `super-browser.exe --install-playwright` | ✓ Locked |
| 8 | Log retention | Logs: 30 days, Audit: 365 days | ✓ Locked |

---

## 15.2 Clarification Questions (ALL ANSWERED ✓)

| # | Question | Answer | Status |
|---|----------|--------|--------|
| A | OpenAPI finalization | Create new complete OpenAPI (Artifact #1) | ✓ Locked |
| B | Playwright install method | Use packaged EXE (`--install-playwright` flag) | ✓ Locked |
| C | NativeShim runtime | Single Windows Service | ✓ Locked |
| D | Port range | 10000-10100 | ✓ Locked |
| E | Firewall changes | Opt-in only (`--apply-firewall`) | ✓ Locked |
| F | DPAPI scope | Machine-scope | ✓ Locked |
| G | Engine runtime | Windows Service | ✓ Locked |
| H | Document date | 2026-01-25 | ✓ Locked |
| I | Playwright version | >=1.40,<1.55 | ✓ Locked |
| J | Pagination | limit/offset | ✓ Locked |
| K | Token file | Separate files with restricted ACL | ✓ Locked |
| L | Tracing | Off by default; on-failure or `--trace` | ✓ Locked |
| M | Migration backup | Yes, automatic | ✓ Locked |

---

## 15.3 Non-Blocking Questions (Decisions/Suggestions)

| # | Question | Recommendation | Notes |
|---|----------|----------------|-------|
| 9 | Dependency manager | venv + pip | Recommended |
| 10 | Test runner | pytest + coverage | Standard |
| 11 | Fingerprint DB editor | JSON import/export in MVP | GUI deferred |

---

## 15.4 Active Assumptions

| Assumption | Status |
|------------|--------|
| VM has network access for `playwright install` | Active |
| Owner provides GitHub runner registration steps | Active |
| Playwright Python 1.x+ will be used | Active |
| GCP VM is trusted and dedicated for testing | Active |
| Network egress rules allow NativeShim to perform external DNS/TLS tests | Active |

---

## 15.5 Future Considerations

Items deferred to post-MVP:
- GUI implementation (Tauri)
- Code signing for production
- Multi-user support
- Cloud sync
- Telemetry (opt-in)
- Master password mode for secrets

