"""
Sync Server Configuration

Settings loaded from environment variables with sensible defaults.
"""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings."""

    # Server
    PORT: int = 8766
    DEBUG: bool = False

    # MongoDB
    MONGODB_URI: str = "mongodb://localhost:27017"
    DATABASE_NAME: str = "superbrowser_sync"

    # JWT Authentication
    JWT_SECRET: str = "change-me-in-production-use-strong-secret"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # Sync Settings
    MAX_SYNC_ITEMS_PER_REQUEST: int = 100
    SYNC_CONFLICT_RESOLUTION: str = "server_wins"  # "server_wins" | "client_wins" | "latest_wins"

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
