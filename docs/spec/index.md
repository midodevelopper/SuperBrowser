# Super Browser Specification

**Version:** 1.1.0
**Status:** Ready for Development
**Last Updated:** 2026-01-26

---

## Quick Navigation

| Document | Description | Priority |
|----------|-------------|----------|
| [Executive Summary](01-executive-summary.md) | Project overview and key features | Start here |
| [Locked Decisions](02-locked-decisions.md) | **IMMUTABLE** architectural decisions | Critical |
| [Architecture](04-architecture.md) | System design and diagrams | Core |
| [API Specification](07-api-specification.md) | REST API reference | Development |
| [Implementation Phases](10-implementation-phases.md) | M0-M4 milestones | Planning |

---

## All Documents

### Core Specification

1. [Executive Summary](01-executive-summary.md) - Project overview, key features, runtime stack
2. [Locked Decisions](02-locked-decisions.md) - **⚠️ IMMUTABLE** - No changes without owner approval
3. [Scope: MVP vs Deferred](03-scope-mvp-deferred.md) - What's in MVP, what's deferred
4. [Architecture](04-architecture.md) - High-level design, module breakdown, interaction flows
5. [Project Structure](05-project-structure.md) - Repository layout, naming conventions

### Data & API

6. [Database Schema](06-database-schema.md) - Tables, migrations, data model
7. [API Specification](07-api-specification.md) - Endpoints, pagination, errors, authentication

### Operations

8. [Locking & Concurrency](08-locking-concurrency.md) - Profile locks, concurrency limits
9. [Observability & Logging](09-observability-logging.md) - Structured logging, audit events, tracing

### Development

10. [Implementation Phases](10-implementation-phases.md) - M0-M4 milestones with acceptance criteria
11. [Testing Strategy](11-testing-strategy.md) - Test levels, E2E scenarios, coverage targets
12. [CI/CD Plan](12-ci-cd-plan.md) - GitHub Actions, self-hosted runner, artifacts

### Deployment

13. [Packaging & Installer](13-packaging-installer.md) - PyInstaller, Inno Setup configuration
14. [Security & Compliance](14-security-compliance.md) - IPC security, secrets, audit trail

### Reference

15. [Open Questions](15-open-questions.md) - Resolved questions and assumptions
16. [Pending Artifacts](16-pending-artifacts.md) - Required deliverables checklist
17. [Developer Checklist](17-developer-checklist.md) - Phase-by-phase implementation guide
18. [Appendices](18-appendices.md) - Additional reference material

---

## Related Documentation

- [Architecture Decision Records](../adr/index.md) - ADR 0001-0006
- [API OpenAPI Spec](../api/openapi.yaml) - Machine-readable API definition
- [Current Status](../verification/CURRENT_STATUS.md) - Milestone completion status

---

## Document Conventions

| Symbol | Meaning |
|--------|---------|
| ✓ Locked | Decision is immutable |
| ⚠️ | Requires special attention |
| [x] | Implemented |
| [ ] | Not yet implemented |
