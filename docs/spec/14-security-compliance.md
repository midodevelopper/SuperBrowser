# 14. Security & Compliance

## 14.1 Secure Local IPC

| Component | Security Measure |
|-----------|------------------|
| NativeShim ↔ Engine | Mutual authentication via token + local TLS |
| OSHelper ↔ Engine | Named pipe with ACLs or token auth |
| API ↔ CLI | Local token header (`X-Local-Token`) |

---

## 14.2 Secrets Management

### Token Storage

| Item | Location | Protection |
|------|----------|------------|
| Engine API token | `%ProgramData%\SuperBrowser\secret.token` | DPAPI + ACL |
| NativeShim token | `%ProgramData%\SuperBrowser\native-shim.token` | DPAPI + ACL |
| OSHelper token | `%ProgramData%\SuperBrowser\os-helper.token` | DPAPI + ACL |
| Proxy credentials | Profile config (encrypted field) | DPAPI |

### ACL Policy
- Token files: Read access ONLY for `SYSTEM` and `Administrators`
- No access for standard users
- Set via `icacls` during installation

### DPAPI Implementation

```python
# Use pywin32 for DPAPI
import win32crypt

# Encrypt
encrypted = win32crypt.CryptProtectData(
    data.encode(), None, None, None, None, 0
)

# Decrypt
decrypted = win32crypt.CryptUnprotectData(
    encrypted, None, None, None, 0
)
```

**Scope:** Machine-level DPAPI (not user-level)
- Secrets accessible to any user on the VM
- Simplifies service access on single-purpose lab VM

---

## 14.3 Audit Trail

**Log ALL security-relevant events:**
- OSHelper actions (MAC change, device name, firewall)
- NativeShim config changes
- TLS profile applications
- Anti-detect policy applications
- Profile lifecycle events
- Session export/import
- Lock acquisition/release
- Authentication events
- Migration events

---

## 14.4 Consent & Policy

- Engine surfaces warnings for aggressive anti-detect modes
- Engine surfaces warnings when OSHelper is invoked
- All system changes documented in audit log
- Dry-run mode available for testing configurations

---

## 14.5 Privacy Controls

| Control | Implementation |
|---------|----------------|
| Secret logging | NEVER log passwords/tokens |
| Seed logging | Redact seeds (use `seed_hash`) |
| Diagnostic bundles | Sanitize PII |
| Telemetry | None (opt-in only for future) |

---

## 14.6 File Permissions

| Path | Permissions |
|------|-------------|
| Token files | `SYSTEM` + `Administrators` read-only |
| Config file | Admin read/write |
| Log files | Write-only for engine service |
| Profile data | Per-profile isolation |

---

## 14.7 Firewall Policy

| Aspect | Policy |
|--------|--------|
| Default behavior | No firewall changes |
| Trigger | Explicit `--apply-firewall` flag only |
| Audit | All changes logged to audit_events |
| Rollback | Automatic on profile stop or uninstall |
| Installer | Does NOT auto-apply firewall rules |

---

## 14.8 Network Security

### Port Allocation
- NativeShim port pool: 10000-10100
- Only bind to localhost (127.0.0.1)
- No external network exposure by default

### TLS/HTTPS
- Engine API: HTTP only (localhost)
- NativeShim internal: Local TLS with self-signed cert
- External proxy connections: Respect upstream TLS

---

## 14.9 Code Signing

| Environment | Policy |
|-------------|--------|
| Lab VM | Not required |
| Production | Required (deferred) |

For production deployment:
- Sign EXE with code signing certificate
- Sign installer with Authenticode
- Include timestamp for long-term validity

