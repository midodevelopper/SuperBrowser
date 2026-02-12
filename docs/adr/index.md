# Architecture Decision Records

This directory contains Architecture Decision Records (ADRs) documenting significant technical decisions made for the Super Browser project.

## What is an ADR?

An ADR captures an architectural decision along with its context and consequences. ADRs help future maintainers understand why decisions were made.

## ADR Index

| ADR | Title | Status |
|-----|-------|--------|
| [0001](0001-python-fastapi-playwright.md) | Python 3.11 + FastAPI + Playwright | Accepted (Locked) |
| [0002](0002-persistent-profile-locking.md) | Persistent Profile Locking Strategy | Accepted (Locked) |
| [0003](0003-packaging-pyinstaller-inno.md) | Packaging with PyInstaller + Inno Setup | Accepted (Locked) |
| [0004](0004-ci-github-actions.md) | CI with GitHub Actions + Self-Hosted Runner | Accepted (Locked) |
| [0005](0005-nativeshim-service.md) | NativeShim as Windows Service | Accepted (Locked) |
| [0006](0006-engine-service.md) | Engine as Windows Service | Accepted (Locked) |

## Status Definitions

| Status | Meaning |
|--------|---------|
| **Proposed** | Under discussion, not yet decided |
| **Accepted** | Decision made and agreed upon |
| **Accepted (Locked)** | Decision is final and should not be changed |
| **Deprecated** | No longer applies, superseded by another ADR |
| **Superseded** | Replaced by a newer ADR |

## ADR Template

```markdown
# ADR XXXX — Title

## Context
What is the issue that we're seeing that is motivating this decision?

## Decision
What is the change that we're proposing and/or doing?

## Status
Proposed | Accepted | Accepted (Locked) | Deprecated | Superseded

## Consequences
What becomes easier or more difficult because of this decision?

## Risks
What risks does this decision introduce?
```

