# ADR 0004 — CI with GitHub Actions + Self-Hosted Runner

## Context

Testing requirements:
- Unit and integration tests can run on cloud runners
- E2E tests require privileged operations (installer, services)
- E2E tests must run on Windows with display
- Need realistic testing environment matching production

## Decision

1. **Use GitHub Actions** as CI/CD platform

2. **Two-tier runner strategy:**
   - Cloud runners: Unit tests, integration tests, linting
   - Self-hosted runner: E2E tests, build, packaging

3. **Self-hosted runner configuration:**
   - Labels: `self-hosted, windows, x64, lab-vm`
   - Runs on same Windows VM used for development
   - Has access to services (Engine, NativeShim)

4. **Artifact collection on failure:**
   - Playwright traces
   - Engine logs
   - Database snapshots (sanitized)

## Status

**Accepted (Locked)**

## Consequences

### Positive
- Fast feedback for unit tests on cloud runners
- Realistic E2E testing on actual target environment
- No cost for cloud E2E runners
- Full access to Windows services

### Negative
- Self-hosted runner requires maintenance
- VM must be running for E2E tests
- Security considerations for self-hosted runners

### Implementation Notes
- VM must host runner per GitHub docs with proper labeling
- Use `runs-on: [self-hosted, windows, x64, lab-vm]` for E2E jobs
- Access and security managed by repository owner

## Risks

- Self-hosted runner downtime blocks E2E tests
- Security: Self-hosted runner has elevated privileges
- Resource contention if VM is used for other purposes

