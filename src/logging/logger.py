"""
Structured Logging Configuration

Configures structured logging using structlog with JSON Lines (JSONL) output.
Supports both console and file logging with proper formatting.
"""

import logging
import os
import sys
from datetime import datetime, timezone
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Any

import structlog


def get_log_dir() -> Path:
    """
    Get the log directory path.

    Uses %ProgramData%\\SuperBrowser\\logs on Windows,
    or ~/.superbrowser/logs on other platforms for development.

    Returns:
        Path: Log directory path
    """
    if sys.platform == "win32":
        program_data = os.environ.get("ProgramData", "C:\\ProgramData")
        log_dir = Path(program_data) / "SuperBrowser" / "logs"
    else:
        # Development fallback for non-Windows
        log_dir = Path.home() / ".superbrowser" / "logs"

    log_dir.mkdir(parents=True, exist_ok=True)
    return log_dir


def add_timestamp(
    logger: logging.Logger | None,
    method_name: str,
    event_dict: dict[str, Any],
) -> dict[str, Any]:
    """Add unix epoch milliseconds timestamp to log event."""
    event_dict["ts"] = int(datetime.now(timezone.utc).timestamp() * 1000)
    return event_dict


def add_service_name(
    logger: logging.Logger | None,
    method_name: str,
    event_dict: dict[str, Any],
) -> dict[str, Any]:
    """Add service name to log event."""
    if "service" not in event_dict:
        event_dict["service"] = "engine"
    return event_dict


def setup_logging(
    level: str = "INFO",
    json_output: bool = True,
    log_to_file: bool = True,
) -> None:
    """
    Configure structured logging for the application.

    Args:
        level: Log level (DEBUG, INFO, WARN, ERROR)
        json_output: Output logs as JSON Lines
        log_to_file: Also write logs to file
    """
    # Configure standard logging
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=getattr(logging, level.upper()),
    )

    # Shared processors for all output
    shared_processors: list[structlog.types.Processor] = [
        structlog.contextvars.merge_contextvars,
        structlog.stdlib.add_log_level,
        add_timestamp,
        add_service_name,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
    ]

    if json_output:
        # JSON output for production
        processors = shared_processors + [
            structlog.processors.JSONRenderer(),
        ]
    else:
        # Pretty console output for development
        processors = shared_processors + [
            structlog.dev.ConsoleRenderer(colors=True),
        ]

    structlog.configure(
        processors=processors,
        wrapper_class=structlog.stdlib.BoundLogger,
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )

    # Set up file logging if requested
    if log_to_file:
        try:
            log_dir = get_log_dir()
            log_file = log_dir / "engine.log"

            # Use RotatingFileHandler for automatic log rotation
            # Max 10MB per file, keep 5 backup files (total 60MB max)
            file_handler = RotatingFileHandler(
                log_file,
                maxBytes=10 * 1024 * 1024,  # 10 MB
                backupCount=5,
                encoding="utf-8",
            )
            file_handler.setLevel(getattr(logging, level.upper()))

            # Use JSON format for file output
            file_handler.setFormatter(logging.Formatter("%(message)s"))

            # Add handler to root logger
            logging.getLogger().addHandler(file_handler)
        except Exception as e:
            # Don't fail startup if file logging fails
            print(f"Warning: Could not set up file logging: {e}", file=sys.stderr)


def get_logger(name: str | None = None) -> structlog.stdlib.BoundLogger:
    """
    Get a configured logger instance.

    Args:
        name: Optional logger name (typically __name__)

    Returns:
        Configured structlog logger
    """
    return structlog.get_logger(name)


# Convenience function for audit logging
async def log_audit_event_async(
    event_type: str,
    actor: str,
    profile_id: str | None = None,
    details: dict[str, Any] | None = None,
) -> None:
    """
    Log an audit event asynchronously.

    These events are stored both in logs and the audit_events database table.

    Args:
        event_type: Type of audit event (e.g., profile.create, profile.start)
        actor: Who triggered the event (cli, api, user, system)
        profile_id: Optional associated profile ID
        details: Optional additional details
    """
    # Import here to avoid circular imports
    from src.db.audit_repository import AuditRepository

    logger = get_logger("audit")
    logger.info(
        "audit_event",
        event_type=event_type,
        actor=actor,
        profile_id=profile_id,
        details=details or {},
    )

    # Write to database
    try:
        await AuditRepository.create(
            event_type=event_type,
            actor=actor,
            profile_id=profile_id,
            details=details,
        )
    except Exception as e:
        logger.error(
            "audit_db_write_failed",
            event_type=event_type,
            error=str(e),
        )


def log_audit_event(
    event_type: str,
    actor: str,
    profile_id: str | None = None,
    details: dict[str, Any] | None = None,
) -> None:
    """
    Log an audit event (sync wrapper - logs to file only).

    For database writes, use log_audit_event_async() instead.

    Args:
        event_type: Type of audit event (e.g., profile.create, profile.start)
        actor: Who triggered the event (cli, api, user, system)
        profile_id: Optional associated profile ID
        details: Optional additional details
    """
    logger = get_logger("audit")
    logger.info(
        "audit_event",
        event_type=event_type,
        actor=actor,
        profile_id=profile_id,
        details=details or {},
    )
