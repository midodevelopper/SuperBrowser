"""
API Routes Package

This package contains all FastAPI route modules for the Super Browser Engine API.
Routes are organized by domain:
- health: Health check endpoints
- profiles: Profile CRUD and lifecycle management
- sessions: Session export/import/restore (M2)
- bookmarks: Bookmark management (M2)
- extensions: Extension pack management (M2)
- anti_detect: Anti-detection policies and testing (M3)
- advanced_presets: Advanced anti-detection presets (M4)
- logs: Log and audit queries
- native_shim: NativeShim control (M4)
- os_helper: OSHelper control (M4)
- tls_profiles: TLS profile management (M4)
- dns_resolvers: DNS resolver management (M4)
- fingerprint_db: Fingerprint database management (M3)
- real_fingerprints: Real device fingerprint management (M4)
- cookie_robot: Profile warming automation (M4)
- synchronizer: Multi-profile synchronization (M4)
"""

from src.api.routes import (
    health,
    profiles,
    sessions,
    bookmarks,
    extensions,
    anti_detect,
    advanced_presets,
    logs,
    tls_profiles,
    dns_resolvers,
    native_shim,
    os_helper,
    real_fingerprints,
    cookie_robot,
    synchronizer,
)

__all__ = [
    "health",
    "profiles",
    "sessions",
    "bookmarks",
    "extensions",
    "anti_detect",
    "advanced_presets",
    "logs",
    "tls_profiles",
    "dns_resolvers",
    "native_shim",
    "os_helper",
    "real_fingerprints",
    "cookie_robot",
    "synchronizer",
]
