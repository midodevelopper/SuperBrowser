# ADR 0001 — Python 3.11 + FastAPI + Playwright

## Context

Need a local Engine, CLI-first, with reliable Playwright persistent context control. Requirements include:
- Tight control over persistent browser contexts
- Extension management
- JS-level anti-detect injection
- REST API with OpenAPI documentation
- WebSocket support for real-time features

Playwright provides persistent-context APIs and `add_init_script` matching requirements.

## Decision

Use the following technology stack:
- **Python 3.11** as primary language
- **FastAPI** for REST + WebSocket engine exposing `/api/v1/` endpoints with OpenAPI docs
- **Playwright (Python async) >=1.40,<1.55** as browser controller using `launch_persistent_context(user_data_dir=...)`
- **SQLite** for local metadata persistence

## Status

**Accepted (Locked)**

## Consequences

### Positive
- Rich ecosystem of Python libraries
- FastAPI provides automatic OpenAPI documentation
- Playwright has excellent persistent context support
- SQLite is simple and requires no external server
- Async support throughout the stack

### Negative
- Playwright binary size requires packaging considerations (onedir chosen)
- Must ensure Playwright browsers installed or bundled
- Python packaging more complex than compiled languages

### Implementation Notes
- Implementers target Python 3.11 in tooling, builds, and installer
- Devs implement asynchronous FastAPI controllers
- Packaging via PyInstaller will produce EXE artifacts
- Must follow Playwright persistent profile constraints

## Risks

- Playwright binary size increases installer size
- Playwright version updates may require testing
- Python performance for high-concurrency scenarios

