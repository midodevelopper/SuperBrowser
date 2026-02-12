"""
Session Management Endpoints

Provides session export, import, and restore operations:
- Export storage-state from profiles
- Import storage-state to profiles
- Restore sessions into profiles
- Cookie management (get, import, export)
- Cookie collector (WebSocket streaming)

Implementation: M2 milestone
"""

import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any

import structlog
from fastapi import APIRouter, File, Form, HTTPException, Query, UploadFile, WebSocket, WebSocketDisconnect
from pydantic import BaseModel, Field

from src.core.playwright_manager import (
    ProfileNotRunningError,
    get_playwright_manager,
)
from src.db.profile_repository import ProfileRepository
from src.services.profile_data import ProfileDataService

logger = structlog.get_logger(__name__)
router = APIRouter()

# Storage directory for exports
STORAGE_DIR = Path("C:/ProgramData/SuperBrowser/storage")
STORAGE_DIR.mkdir(parents=True, exist_ok=True)


# ============================================================================
# Schemas
# ============================================================================


class ExportRequest(BaseModel):
    """Request for session export."""

    profile_id: str = Field(..., description="UUID of the profile to export from")
    include_local_storage: bool = Field(True, description="Include localStorage in export")
    include_session_storage: bool = Field(True, description="Include sessionStorage in export")


class ExportResponse(BaseModel):
    """Response for session export."""

    export_id: str
    export_path: str
    profile_id: str
    cookies_count: int
    origins_count: int
    created_at: str


class ImportRequest(BaseModel):
    """Request for session import."""

    profile_id: str | None = Field(None, description="Target profile ID (creates new if not specified)")
    profile_name: str | None = Field(None, description="Name for new profile if creating")


class ImportResponse(BaseModel):
    """Response for session import."""

    profile_id: str
    imported_cookies: int
    imported_origins: int


class RestoreRequest(BaseModel):
    """Request for session restore."""

    profile_id: str
    export_id: str | None = Field(None, description="Export ID to restore from")
    export_path: str | None = Field(None, description="Path to storage state file")
    start_profile: bool = Field(True, description="Start the profile after restore")


class RestoreResponse(BaseModel):
    """Response for session restore."""

    profile_id: str
    restored: bool
    started: bool
    run_id: str | None = None


class CookieResponse(BaseModel):
    """Response for cookie operations."""

    name: str
    value: str
    domain: str
    path: str
    expires: float | None = None
    httpOnly: bool = False
    secure: bool = False
    sameSite: str | None = None


class CookieImportResponse(BaseModel):
    """Response for cookie import."""

    imported: int
    failed: int
    errors: list[str] = []


class CookieExportResponse(BaseModel):
    """Response for cookie export."""

    export_path: str
    format: str
    cookies_count: int


# ============================================================================
# Session Export
# ============================================================================


@router.post("/sessions/export", response_model=ExportResponse)
async def export_session(
    profile_id: str = Form(..., description="UUID of the profile to export from"),
    include_local_storage: bool = Form(True),
    include_session_storage: bool = Form(True),
) -> ExportResponse:
    """
    Export session/storage-state from a profile (running or stopped).

    Exports cookies, localStorage, and sessionStorage to a JSON file.
    If the profile is running, exports live state. If stopped, exports from user data directory.

    Args:
        profile_id: UUID of the profile to export from
        include_local_storage: Whether to include localStorage
        include_session_storage: Whether to include sessionStorage

    Returns:
        ExportResponse: Export details including path
    """
    # Verify profile exists
    profile = await ProfileRepository.get_by_id(profile_id)
    if not profile:
        raise HTTPException(
            status_code=404,
            detail={"code": "PROFILE_NOT_FOUND", "message": f"Profile {profile_id} not found"},
        )

    manager = get_playwright_manager()

    # Generate export ID and path
    export_id = str(uuid.uuid4())
    export_dir = STORAGE_DIR / "exports" / profile_id
    export_dir.mkdir(parents=True, exist_ok=True)
    export_path = export_dir / f"{export_id}.json"

    cookies_count = 0
    origins_count = 0

    try:
        # Check if profile is running
        if await manager.is_running(profile_id):
            # Export from running browser (full state with localStorage)
            state = await manager.export_storage_state(profile_id, str(export_path))
            cookies_count = len(state.get("cookies", []))
            origins_count = len(state.get("origins", []))
            logger.info("session_exported_live", profile_id=profile_id, cookies=cookies_count)
        else:
            # Export from stopped browser (cookies only from user data dir)
            state = ProfileDataService.export_session_offline(profile.user_data_dir, export_path)
            cookies_count = len(state.get("cookies", []))
            origins_count = 0  # localStorage not accessible offline
            logger.info("session_exported_offline", profile_id=profile_id, cookies=cookies_count)

        return ExportResponse(
            export_id=export_id,
            export_path=str(export_path),
            profile_id=profile_id,
            cookies_count=cookies_count,
            origins_count=origins_count,
            created_at=datetime.utcnow().isoformat(),
        )

    except Exception as e:
        logger.error("session_export_failed", profile_id=profile_id, error=str(e))
        raise HTTPException(
            status_code=500,
            detail={"code": "EXPORT_FAILED", "message": str(e)},
        )


# ============================================================================
# Session Import
# ============================================================================


@router.post("/sessions/import", response_model=ImportResponse)
async def import_session(
    file: UploadFile = File(..., description="Storage state JSON file"),
    profile_id: str | None = Form(None, description="Target profile ID"),
    profile_name: str | None = Form(None, description="Name for new profile"),
) -> ImportResponse:
    """
    Import session/storage-state into a profile.

    If profile_id is not specified, creates a new profile.
    The storage state file should be in Playwright format.

    Args:
        file: Session file to import (JSON)
        profile_id: Optional target profile (creates new if not specified)
        profile_name: Name for new profile if creating

    Returns:
        ImportResponse: Import details
    """
    # Read and parse uploaded file
    try:
        content = await file.read()
        state = json.loads(content)
    except json.JSONDecodeError as e:
        raise HTTPException(
            status_code=400,
            detail={"code": "INVALID_FORMAT", "message": f"Invalid JSON: {e}"},
        )

    # Validate storage state structure
    if not isinstance(state, dict):
        raise HTTPException(
            status_code=400,
            detail={"code": "INVALID_FORMAT", "message": "Storage state must be a JSON object"},
        )

    cookies = state.get("cookies", [])
    origins = state.get("origins", [])

    # Get or create profile
    if profile_id:
        profile = await ProfileRepository.get_by_id(profile_id)
        if not profile:
            raise HTTPException(
                status_code=404,
                detail={"code": "PROFILE_NOT_FOUND", "message": f"Profile {profile_id} not found"},
            )
    else:
        # Create new profile
        name = profile_name or f"Imported Session {datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"
        profile = await ProfileRepository.create(name=name)
        profile_id = profile.id

    # Save storage state to profile's storage directory
    storage_dir = STORAGE_DIR / "imports" / profile_id
    storage_dir.mkdir(parents=True, exist_ok=True)
    storage_path = storage_dir / "storage_state.json"

    with open(storage_path, "w") as f:
        json.dump(state, f, indent=2)

    logger.info(
        "session_imported",
        profile_id=profile_id,
        cookies=len(cookies),
        origins=len(origins),
    )

    return ImportResponse(
        profile_id=profile_id,
        imported_cookies=len(cookies),
        imported_origins=len(origins),
    )


# ============================================================================
# Session Restore
# ============================================================================


@router.post("/sessions/restore", response_model=RestoreResponse)
async def restore_session(request: RestoreRequest) -> RestoreResponse:
    """
    Restore a session into a profile and optionally start it.

    Loads storage state from a previous export and applies it when starting the profile.

    Args:
        request: Restore parameters

    Returns:
        RestoreResponse: Restore status
    """
    # Verify profile exists
    profile = await ProfileRepository.get_by_id(request.profile_id)
    if not profile:
        raise HTTPException(
            status_code=404,
            detail={"code": "PROFILE_NOT_FOUND", "message": f"Profile {request.profile_id} not found"},
        )

    # Find storage state file
    storage_path = None

    if request.export_path:
        storage_path = Path(request.export_path)
    elif request.export_id:
        storage_path = STORAGE_DIR / "exports" / request.profile_id / f"{request.export_id}.json"
    else:
        # Look for imported storage state
        storage_path = STORAGE_DIR / "imports" / request.profile_id / "storage_state.json"

    if not storage_path.exists():
        raise HTTPException(
            status_code=404,
            detail={
                "code": "STORAGE_STATE_NOT_FOUND",
                "message": f"Storage state file not found: {storage_path}",
            },
        )

    # Update profile config with storage_state path
    config = profile.config_json or {}
    config["storage_state"] = str(storage_path)

    await ProfileRepository.update(
        profile_id=request.profile_id,
        config=config,
    )

    logger.info(
        "session_restore_configured",
        profile_id=request.profile_id,
        storage_path=str(storage_path),
    )

    # Optionally start the profile
    run_id = None
    started = False

    if request.start_profile:
        manager = get_playwright_manager()

        # Check if already running
        if await manager.is_running(request.profile_id):
            raise HTTPException(
                status_code=409,
                detail={
                    "code": "PROFILE_RUNNING",
                    "message": "Profile is already running. Stop it first to restore session.",
                },
            )

        try:
            from src.core.lock_manager import ProfileLockedError

            run_id = await manager.launch_profile(profile=profile, headless=False)
            started = True

            logger.info(
                "session_restored_and_started",
                profile_id=request.profile_id,
                run_id=run_id,
            )

        except ProfileLockedError as e:
            raise HTTPException(
                status_code=409,
                detail={
                    "code": "PROFILE_LOCKED",
                    "message": str(e),
                    "lock_info": e.lock_info,
                },
            )
        except Exception as e:
            logger.error("session_restore_start_failed", error=str(e))
            # Still return success for restore, just note start failed
            pass

    return RestoreResponse(
        profile_id=request.profile_id,
        restored=True,
        started=started,
        run_id=run_id,
    )


# ============================================================================
# Cookie Endpoints
# ============================================================================


@router.get("/profiles/{profile_id}/cookies", response_model=list[CookieResponse])
async def get_cookies(
    profile_id: str,
    urls: str | None = Query(None, description="Comma-separated URLs to filter cookies"),
) -> list[CookieResponse]:
    """
    Get cookies from a profile (running or stopped).

    If the profile is running, gets live cookies from browser.
    If stopped, reads cookies directly from the profile's data directory.

    Args:
        profile_id: UUID of the profile
        urls: Optional comma-separated URLs to filter cookies

    Returns:
        List of cookies
    """
    # Verify profile exists
    profile = await ProfileRepository.get_by_id(profile_id)
    if not profile:
        raise HTTPException(
            status_code=404,
            detail={"code": "PROFILE_NOT_FOUND", "message": f"Profile {profile_id} not found"},
        )

    manager = get_playwright_manager()
    cookies = []

    # Try to get cookies from running browser first
    if await manager.is_running(profile_id):
        try:
            url_list = urls.split(",") if urls else None
            cookies = await manager.get_cookies(profile_id, url_list)
            logger.info("cookies_retrieved_from_running_browser", profile_id=profile_id, count=len(cookies))
        except Exception as e:
            logger.warning("cookies_from_browser_failed", error=str(e))
            # Fall back to offline read
            cookies = ProfileDataService.read_cookies_offline(profile.user_data_dir)
    else:
        # Browser not running - read directly from user data directory
        cookies = ProfileDataService.read_cookies_offline(profile.user_data_dir)
        logger.info("cookies_retrieved_offline", profile_id=profile_id, count=len(cookies))

    # Filter by URLs if provided
    if urls and cookies:
        url_list = [u.strip() for u in urls.split(",")]
        filtered = []
        for c in cookies:
            domain = c.get("domain", "")
            for url in url_list:
                if domain in url or url.endswith(domain.lstrip(".")):
                    filtered.append(c)
                    break
        cookies = filtered

    return [
        CookieResponse(
            name=c["name"],
            value=c["value"],
            domain=c["domain"],
            path=c["path"],
            expires=c.get("expires"),
            httpOnly=c.get("httpOnly", False),
            secure=c.get("secure", False),
            sameSite=c.get("sameSite"),
        )
        for c in cookies
    ]


@router.post("/profiles/{profile_id}/cookies/import", response_model=CookieImportResponse)
async def import_cookies(
    profile_id: str,
    file: UploadFile = File(..., description="Cookie file (JSON or Netscape format)"),
    merge: bool = Form(True, description="Merge with existing cookies"),
    format: str = Form("auto", description="Format: auto, json, netscape"),
) -> CookieImportResponse:
    """
    Import cookies into a profile (running or stopped).

    Supports JSON (Playwright format) and Netscape format.
    Works with both running browsers (live import) and stopped browsers (file-based import).

    Args:
        profile_id: UUID of the profile
        file: Cookie file to import
        merge: Whether to merge with existing cookies (if False, clears first)
        format: Cookie file format

    Returns:
        Import statistics
    """
    # Verify profile exists
    profile = await ProfileRepository.get_by_id(profile_id)
    if not profile:
        raise HTTPException(
            status_code=404,
            detail={"code": "PROFILE_NOT_FOUND", "message": f"Profile {profile_id} not found"},
        )

    # Read file content
    content = await file.read()
    content_str = content.decode("utf-8")

    # Parse cookies based on format
    cookies = []
    errors = []

    if format == "auto":
        # Try to detect format
        format = "json" if content_str.strip().startswith("[") or content_str.strip().startswith("{") else "netscape"

    if format == "json":
        try:
            data = json.loads(content_str)
            # Handle both array and {cookies: [...]} format
            if isinstance(data, list):
                cookies = data
            elif isinstance(data, dict) and "cookies" in data:
                cookies = data["cookies"]
            else:
                raise ValueError("Invalid JSON cookie format")
        except json.JSONDecodeError as e:
            raise HTTPException(
                status_code=400,
                detail={"code": "INVALID_FORMAT", "message": f"Invalid JSON: {e}"},
            )

    elif format == "netscape":
        # Parse Netscape cookie format
        for line in content_str.splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            try:
                parts = line.split("\t")
                if len(parts) >= 7:
                    cookies.append({
                        "domain": parts[0],
                        "path": parts[2],
                        "secure": parts[3].upper() == "TRUE",
                        "expires": int(parts[4]) if parts[4] != "0" else None,
                        "name": parts[5],
                        "value": parts[6],
                    })
            except Exception as e:
                errors.append(f"Failed to parse line: {line[:50]}...")

    manager = get_playwright_manager()
    imported = 0

    # Check if browser is running
    if await manager.is_running(profile_id):
        # Live import to running browser
        try:
            if not merge:
                await manager.clear_cookies(profile_id)

            if cookies:
                await manager.add_cookies(profile_id, cookies)
                imported = len(cookies)

            logger.info("cookies_imported_live", profile_id=profile_id, imported=imported)

        except Exception as e:
            errors.append(f"Live import failed: {e}")
            # Fall back to offline import
            imported, offline_errors = ProfileDataService.write_cookies_offline(
                profile.user_data_dir, cookies, merge=merge
            )
            errors.extend(offline_errors)
    else:
        # Offline import directly to user data directory
        imported, offline_errors = ProfileDataService.write_cookies_offline(
            profile.user_data_dir, cookies, merge=merge
        )
        errors.extend(offline_errors)
        logger.info("cookies_imported_offline", profile_id=profile_id, imported=imported)

    return CookieImportResponse(
        imported=imported,
        failed=len(errors),
        errors=errors,
    )


@router.post("/profiles/{profile_id}/cookies/export", response_model=CookieExportResponse)
async def export_cookies(
    profile_id: str,
    format: str = Form("playwright", description="Export format: playwright, netscape, json"),
) -> CookieExportResponse:
    """
    Export cookies from a profile (running or stopped).

    If the profile is running, exports live cookies from browser.
    If stopped, exports cookies directly from the profile's data directory.

    Args:
        profile_id: UUID of the profile
        format: Export format (playwright, netscape, json)

    Returns:
        Export details including path
    """
    # Verify profile exists
    profile = await ProfileRepository.get_by_id(profile_id)
    if not profile:
        raise HTTPException(
            status_code=404,
            detail={"code": "PROFILE_NOT_FOUND", "message": f"Profile {profile_id} not found"},
        )

    manager = get_playwright_manager()
    cookies = []

    # Try to get cookies from running browser first
    if await manager.is_running(profile_id):
        try:
            cookies = await manager.get_cookies(profile_id)
            logger.info("cookies_export_from_running_browser", profile_id=profile_id, count=len(cookies))
        except Exception as e:
            logger.warning("cookies_export_from_browser_failed", error=str(e))
            # Fall back to offline read
            cookies = ProfileDataService.read_cookies_offline(profile.user_data_dir)
    else:
        # Browser not running - read directly from user data directory
        cookies = ProfileDataService.read_cookies_offline(profile.user_data_dir)
        logger.info("cookies_export_offline", profile_id=profile_id, count=len(cookies))

    # Prepare export directory
    export_dir = STORAGE_DIR / "cookies" / profile_id
    export_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")

    if format == "netscape":
        export_path = export_dir / f"cookies_{timestamp}.txt"
        lines = ["# Netscape HTTP Cookie File"]
        for c in cookies:
            lines.append(
                f"{c['domain']}\tTRUE\t{c['path']}\t"
                f"{'TRUE' if c.get('secure') else 'FALSE'}\t"
                f"{int(c.get('expires', 0))}\t{c['name']}\t{c['value']}"
            )
        export_path.write_text("\n".join(lines))

    else:  # playwright or json
        export_path = export_dir / f"cookies_{timestamp}.json"
        if format == "playwright":
            # Playwright storage_state format
            state = {"cookies": cookies, "origins": []}
        else:
            # Plain JSON array
            state = cookies

        with open(export_path, "w") as f:
            json.dump(state, f, indent=2)

    logger.info(
        "cookies_exported",
        profile_id=profile_id,
        format=format,
        count=len(cookies),
    )

    return CookieExportResponse(
        export_path=str(export_path),
        format=format,
        cookies_count=len(cookies),
    )


# ============================================================================
# Cookie Collector (WebSocket)
# ============================================================================


@router.websocket("/profiles/{profile_id}/cookies/collect")
async def cookie_collector(websocket: WebSocket, profile_id: str):
    """
    WebSocket endpoint for real-time cookie collection.

    Streams cookie events as they happen in the browser.
    Sends JSON messages with cookie data when cookies change.

    Message format:
    {
        "event": "cookie_added" | "cookie_removed" | "cookie_changed",
        "cookie": { ... cookie data ... },
        "timestamp": "ISO timestamp"
    }
    """
    await websocket.accept()

    # Verify profile exists
    profile = await ProfileRepository.get_by_id(profile_id)
    if not profile:
        await websocket.send_json({
            "event": "error",
            "code": "PROFILE_NOT_FOUND",
            "message": f"Profile {profile_id} not found",
        })
        await websocket.close()
        return

    manager = get_playwright_manager()
    context = await manager.get_context(profile_id)

    if not context:
        await websocket.send_json({
            "event": "error",
            "code": "PROFILE_NOT_RUNNING",
            "message": f"Profile {profile_id} is not running",
        })
        await websocket.close()
        return

    # Track known cookies for change detection
    known_cookies: dict[str, dict] = {}

    # Get initial cookies
    initial_cookies = await context.cookies()
    for cookie in initial_cookies:
        key = f"{cookie['domain']}_{cookie['name']}_{cookie['path']}"
        known_cookies[key] = cookie

    await websocket.send_json({
        "event": "connected",
        "profile_id": profile_id,
        "initial_cookies": len(initial_cookies),
        "timestamp": datetime.utcnow().isoformat(),
    })

    logger.info(
        "cookie_collector_started",
        profile_id=profile_id,
        initial_cookies=len(initial_cookies),
    )

    try:
        # Poll for cookie changes
        while True:
            # Check if still running
            if not await manager.is_running(profile_id):
                await websocket.send_json({
                    "event": "profile_stopped",
                    "profile_id": profile_id,
                    "timestamp": datetime.utcnow().isoformat(),
                })
                break

            # Get current cookies
            current_cookies = await context.cookies()
            current_keys = set()

            for cookie in current_cookies:
                key = f"{cookie['domain']}_{cookie['name']}_{cookie['path']}"
                current_keys.add(key)

                if key not in known_cookies:
                    # New cookie
                    known_cookies[key] = cookie
                    await websocket.send_json({
                        "event": "cookie_added",
                        "cookie": cookie,
                        "timestamp": datetime.utcnow().isoformat(),
                    })
                elif known_cookies[key]["value"] != cookie["value"]:
                    # Changed cookie
                    known_cookies[key] = cookie
                    await websocket.send_json({
                        "event": "cookie_changed",
                        "cookie": cookie,
                        "timestamp": datetime.utcnow().isoformat(),
                    })

            # Check for removed cookies
            removed_keys = set(known_cookies.keys()) - current_keys
            for key in removed_keys:
                removed_cookie = known_cookies.pop(key)
                await websocket.send_json({
                    "event": "cookie_removed",
                    "cookie": removed_cookie,
                    "timestamp": datetime.utcnow().isoformat(),
                })

            # Wait before next poll
            import asyncio
            await asyncio.sleep(1)

    except WebSocketDisconnect:
        logger.info("cookie_collector_disconnected", profile_id=profile_id)
    except Exception as e:
        logger.error("cookie_collector_error", profile_id=profile_id, error=str(e))
        try:
            await websocket.send_json({
                "event": "error",
                "message": str(e),
                "timestamp": datetime.utcnow().isoformat(),
            })
        except Exception:
            pass
    finally:
        logger.info("cookie_collector_ended", profile_id=profile_id)


# ============================================================================
# Profile Data Directory Info
# ============================================================================


class ProfileDataInfoResponse(BaseModel):
    """Response for profile data directory info."""

    user_data_dir: str
    exists: bool
    cookies_count: int
    bookmarks_count: int
    history_exists: bool
    local_storage_exists: bool
    size_mb: float


@router.get("/profiles/{profile_id}/data-info", response_model=ProfileDataInfoResponse)
async def get_profile_data_info(profile_id: str) -> ProfileDataInfoResponse:
    """
    Get information about a profile's data directory.

    Provides stats on cookies, bookmarks, storage, etc.
    Works whether the browser is running or stopped.

    Args:
        profile_id: UUID of the profile

    Returns:
        ProfileDataInfoResponse: Data directory statistics
    """
    profile = await ProfileRepository.get_by_id(profile_id)
    if not profile:
        raise HTTPException(
            status_code=404,
            detail={"code": "PROFILE_NOT_FOUND", "message": f"Profile {profile_id} not found"},
        )

    info = ProfileDataService.get_profile_data_info(profile.user_data_dir)

    return ProfileDataInfoResponse(
        user_data_dir=info["user_data_dir"],
        exists=info["exists"],
        cookies_count=info["cookies_count"],
        bookmarks_count=info["bookmarks_count"],
        history_exists=info["history_exists"],
        local_storage_exists=info["local_storage_exists"],
        size_mb=info["size_mb"],
    )
