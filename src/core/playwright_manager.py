"""
Playwright Browser Manager

Manages Playwright browser instances with persistent contexts.
Handles browser lifecycle, including launching and stopping profiles.
"""

import asyncio
import json
import os
from pathlib import Path
from typing import Any
from datetime import datetime, timezone

import structlog
from playwright.async_api import Browser, BrowserContext, Playwright, async_playwright, Page, Request, Response, ConsoleMessage, Error

from src.core.lock_manager import LockManager, ProfileLockedError
from src.db.models import Profile
from src.db.run_instance_repository import RunInstanceRepository
from src.db.anti_detection_policy_repository import AntiDetectionPolicyRepository
from src.db.browser_logs_repository import BrowserLogsRepository
from src.anti_detect.script_generator import generate_anti_detect_script
from src.services.ip_geolocation import fill_config_from_ip

logger = structlog.get_logger(__name__)


class PlaywrightError(Exception):
    """Base exception for Playwright-related errors."""

    pass


class BrowserLaunchError(PlaywrightError):
    """Raised when browser fails to launch."""

    pass


class ProfileNotRunningError(PlaywrightError):
    """Raised when trying to stop a profile that isn't running."""

    pass


class ConcurrencyLimitError(PlaywrightError):
    """Raised when concurrency limit is reached."""

    def __init__(self, running_count: int, limit: int, limit_type: str = "hard"):
        self.running_count = running_count
        self.limit = limit
        self.limit_type = limit_type
        super().__init__(
            f"{limit_type.title()} limit reached: {running_count}/{limit} profiles running"
        )


class PlaywrightManager:
    """
    Manages Playwright browser instances.

    Handles:
    - Launching persistent browser contexts
    - Stopping browser sessions
    - Tracking running browsers
    - Enforcing concurrency limits
    - Capturing browser DevTools logs (console, network, errors)
    """

    # Concurrency limits
    SOFT_LIMIT: int = 10  # Warning threshold - will log warning but allow
    HARD_LIMIT: int = 15  # Rejection threshold - will raise ConcurrencyLimitError

    def __init__(self):
        self._playwright: Playwright | None = None
        self._contexts: dict[str, BrowserContext] = {}  # profile_id -> context
        self._run_ids: dict[str, str] = {}  # profile_id -> run_id
        self._request_times: dict[str, float] = {}  # request_id -> start_time for duration calc
        self._lock = asyncio.Lock()

    async def _ensure_playwright(self) -> Playwright:
        """Ensure Playwright is initialized."""
        if self._playwright is None:
            self._playwright = await async_playwright().start()
            logger.info("playwright_initialized")
        return self._playwright

    async def launch_profile(
        self,
        profile: Profile,
        headless: bool = False,
        open_urls: list[str] | None = None,
        proxy: dict[str, Any] | None = None,
    ) -> str:
        """
        Launch a browser with persistent context for a profile.

        Args:
            profile: Profile to launch
            headless: Run in headless mode
            open_urls: URLs to open on launch
            proxy: Proxy configuration

        Returns:
            run_id: Run instance ID

        Raises:
            ProfileLockedError: If profile is already running
            BrowserLaunchError: If browser fails to launch
        """
        async with self._lock:
            # Check if already running
            if profile.id in self._contexts:
                existing_run_id = self._run_ids.get(profile.id)
                raise ProfileLockedError(
                    profile.id,
                    {"run_id": existing_run_id, "status": "already_running"},
                )

            # Check concurrency limits
            running_count = len(self._contexts)

            # Hard limit - reject new launches
            if running_count >= self.HARD_LIMIT:
                logger.error(
                    "hard_limit_reached",
                    running=running_count,
                    limit=self.HARD_LIMIT,
                    profile_id=profile.id,
                )
                raise ConcurrencyLimitError(running_count, self.HARD_LIMIT, "hard")

            # Soft limit - warn but allow
            if running_count >= self.SOFT_LIMIT:
                logger.warning(
                    "soft_limit_reached",
                    running=running_count,
                    limit=self.SOFT_LIMIT,
                    profile_id=profile.id,
                    message=f"Approaching hard limit ({self.HARD_LIMIT}), consider stopping some profiles",
                )

            # Ensure user_data_dir exists
            user_data_dir = Path(profile.user_data_dir)
            user_data_dir.mkdir(parents=True, exist_ok=True)

            # Create run instance record
            run_instance = await RunInstanceRepository.create(
                profile_id=profile.id,
                status="STARTING",
            )
            run_id = run_instance.id

            try:
                # Acquire lock
                LockManager.acquire_lock(
                    user_data_dir=profile.user_data_dir,
                    run_id=run_id,
                )

                # Initialize Playwright
                pw = await self._ensure_playwright()

                # Apply IP-based auto-fill if any fill_*_based_on_ip flags are enabled
                config = profile.config_json or {}
                proxy_url = None
                if proxy:
                    # Build proxy URL for geolocation lookup
                    server = proxy.get("server", "")
                    username = proxy.get("username")
                    password = proxy.get("password")
                    if username and password:
                        # Insert credentials into URL: http://user:pass@host:port
                        if "://" in server:
                            scheme, rest = server.split("://", 1)
                            proxy_url = f"{scheme}://{username}:{password}@{rest}"
                        else:
                            proxy_url = f"http://{username}:{password}@{server}"
                    else:
                        proxy_url = server
                elif config.get("proxy", {}).get("server"):
                    # Use proxy from config if not passed directly
                    proxy_cfg = config["proxy"]
                    server = proxy_cfg.get("server", "")
                    username = proxy_cfg.get("username")
                    password = proxy_cfg.get("password")
                    if username and password:
                        if "://" in server:
                            scheme, rest = server.split("://", 1)
                            proxy_url = f"{scheme}://{username}:{password}@{rest}"
                        else:
                            proxy_url = f"http://{username}:{password}@{server}"
                    else:
                        proxy_url = server

                # Fill config based on IP geolocation if flags are enabled
                updated_config, geo_result = await fill_config_from_ip(config, proxy_url)
                if geo_result.success:
                    # Store the updated config for this launch
                    profile.config_json = updated_config
                    logger.info(
                        "ip_geolocation_applied",
                        profile_id=profile.id,
                        ip=geo_result.ip,
                        country=geo_result.country_code,
                        timezone=geo_result.timezone,
                    )

                # Build launch options
                launch_options = self._build_launch_options(
                    profile=profile,
                    headless=headless,
                    proxy=proxy,
                )

                logger.info(
                    "launching_browser",
                    profile_id=profile.id,
                    run_id=run_id,
                    headless=headless,
                    user_data_dir=profile.user_data_dir,
                )

                # Launch persistent context (Chromium)
                context = await pw.chromium.launch_persistent_context(
                    user_data_dir=profile.user_data_dir,
                    **launch_options,
                )

                # Inject anti-detection script if policy is configured or fingerprint settings exist
                config = profile.config_json or {}
                has_fingerprint_config = any(
                    key in config for key in ['canvas', 'webgl', 'audio', 'navigator', 'webrtc', 'fonts', 'media', 'clientrects']
                )

                # Extract advanced features config from profile (prefer config.advanced)
                advanced_features_keys = [
                    'automation', 'client_hints', 'webgpu', 'port_scan_protection',
                    'battery', 'network_info', 'sensors', 'preferences', 'permissions',
                    'speech_synthesis', 'drm', 'privacy_mode', 'display', 'hardware_noise',
                    'media_codecs', 'keyboard_layout', 'tls_fingerprint', 'dns', 'cookie_robot'
                ]
                advanced_config = None
                advanced_from_config = config.get("advanced")
                if isinstance(advanced_from_config, dict):
                    advanced_config = advanced_from_config
                elif any(key in config for key in advanced_features_keys):
                    # Backwards compatibility: support legacy root-level advanced keys
                    advanced_config = {
                        key: config[key] for key in advanced_features_keys
                        if key in config and isinstance(config.get(key), dict)
                    }

                if profile.anti_detection_policy_id or has_fingerprint_config or advanced_config:
                    await self._inject_anti_detection(
                        context=context,
                        policy_id=profile.anti_detection_policy_id,
                        profile_id=profile.id,
                        config_techniques=config if has_fingerprint_config else None,
                        advanced_config=advanced_config,
                    )

                # Inject profile name in browser title if enabled
                browser_features = config.get("browser_features", {})
                if browser_features.get("show_profile_name", False):
                    await self._inject_profile_name_title(context, profile.name)

                # Store context
                self._contexts[profile.id] = context
                self._run_ids[profile.id] = run_id

                # Set up browser logging (console, network, errors)
                await self._setup_browser_logging(context, profile.id, run_id)

                # Update run instance to RUNNING
                # Note: Playwright doesn't expose browser PID directly for persistent contexts
                await RunInstanceRepository.mark_running(run_id, pid=0)

                # Open URLs if provided
                if open_urls:
                    for url in open_urls:
                        page = await context.new_page()
                        await page.goto(url)
                        logger.info(
                            "page_opened",
                            profile_id=profile.id,
                            url=url,
                        )

                # If no URLs and no pages, open a blank page
                if not context.pages:
                    await context.new_page()

                logger.info(
                    "browser_launched",
                    profile_id=profile.id,
                    run_id=run_id,
                )

                return run_id

            except ProfileLockedError:
                # Lock failed, clean up run instance
                await RunInstanceRepository.mark_failed(
                    run_id, "Profile is locked by another session"
                )
                raise

            except Exception as e:
                # Browser launch failed, clean up with detailed error message
                import traceback
                error_type = type(e).__name__
                error_msg = str(e) or "Unknown error"
                detailed_error = f"{error_type}: {error_msg}"

                # Capture additional context for common errors
                if "Executable doesn't exist" in error_msg:
                    detailed_error += " (Chromium may not be installed. Run 'playwright install chromium')"
                elif "Target page, context or browser has been closed" in error_msg:
                    detailed_error += " (Browser was closed unexpectedly)"
                elif "net::ERR" in error_msg:
                    detailed_error += " (Network error - check proxy settings)"

                await RunInstanceRepository.mark_failed(run_id, detailed_error)
                LockManager.release_lock(profile.user_data_dir, run_id)
                logger.error(
                    "browser_launch_failed",
                    profile_id=profile.id,
                    run_id=run_id,
                    error=detailed_error,
                    error_type=error_type,
                    traceback=traceback.format_exc(),
                )
                raise BrowserLaunchError(f"Failed to launch browser: {detailed_error}") from e

    async def stop_profile(self, profile_id: str, run_id: str | None = None) -> bool:
        """
        Stop a running browser profile.

        Args:
            profile_id: Profile UUID
            run_id: Optional run_id to verify

        Returns:
            True if stopped successfully

        Raises:
            ProfileNotRunningError: If profile isn't running
        """
        async with self._lock:
            context = self._contexts.get(profile_id)

            if not context:
                raise ProfileNotRunningError(f"Profile {profile_id} is not running")

            stored_run_id = self._run_ids.get(profile_id)
            if run_id and stored_run_id and run_id != stored_run_id:
                logger.warning(
                    "stop_run_id_mismatch",
                    profile_id=profile_id,
                    requested_run_id=run_id,
                    actual_run_id=stored_run_id,
                )

            try:
                # Close the context
                await context.close()
                logger.info(
                    "browser_stopped",
                    profile_id=profile_id,
                    run_id=stored_run_id,
                )

                # Update run instance
                if stored_run_id:
                    await RunInstanceRepository.mark_stopped(stored_run_id)

                # Clean up tracking
                del self._contexts[profile_id]
                if profile_id in self._run_ids:
                    del self._run_ids[profile_id]

                return True

            except Exception as e:
                import traceback
                error_type = type(e).__name__
                error_msg = str(e) or "Unknown error"
                detailed_error = f"Stop failed - {error_type}: {error_msg}"

                logger.error(
                    "browser_stop_failed",
                    profile_id=profile_id,
                    error=detailed_error,
                    error_type=error_type,
                    traceback=traceback.format_exc(),
                )

                # Still try to clean up
                if profile_id in self._contexts:
                    del self._contexts[profile_id]
                if profile_id in self._run_ids:
                    del self._run_ids[profile_id]

                if stored_run_id:
                    await RunInstanceRepository.mark_failed(stored_run_id, detailed_error)

                return False

    async def get_profile_status(self, profile_id: str) -> dict[str, Any]:
        """
        Get the current status of a profile.

        Args:
            profile_id: Profile UUID

        Returns:
            Status dict with run_id, pid, status, etc.
        """
        # Check if running in this manager
        if profile_id in self._contexts:
            run_id = self._run_ids.get(profile_id)
            return {
                "status": "running",
                "run_id": run_id,
                "pid": None,  # Playwright doesn't expose PID for persistent contexts
            }

        # Check database for latest run instance
        run_instance = await RunInstanceRepository.get_latest_by_profile(profile_id)

        if run_instance:
            return {
                "status": run_instance.status.lower(),
                "run_id": run_instance.id,
                "pid": run_instance.pid,
                "start_ts": run_instance.start_ts,
                "end_ts": run_instance.end_ts,
                "error_message": run_instance.error_message,
            }

        return {
            "status": "stopped",
            "run_id": None,
            "pid": None,
        }

    async def is_running(self, profile_id: str) -> bool:
        """Check if a profile is currently running."""
        return profile_id in self._contexts

    async def get_running_profiles(self) -> list[str]:
        """Get list of currently running profile IDs."""
        return list(self._contexts.keys())

    async def get_concurrency_status(self) -> dict[str, Any]:
        """
        Get current concurrency status.

        Returns:
            Dict with running_count, soft_limit, hard_limit, available_slots, status
        """
        running_count = len(self._contexts)
        return {
            "running_count": running_count,
            "soft_limit": self.SOFT_LIMIT,
            "hard_limit": self.HARD_LIMIT,
            "available_slots": max(0, self.HARD_LIMIT - running_count),
            "status": (
                "critical" if running_count >= self.HARD_LIMIT
                else "warning" if running_count >= self.SOFT_LIMIT
                else "normal"
            ),
        }

    async def stop_all(self) -> int:
        """
        Stop all running browser profiles.

        Returns:
            Number of profiles stopped
        """
        stopped = 0
        profile_ids = list(self._contexts.keys())

        for profile_id in profile_ids:
            try:
                await self.stop_profile(profile_id)
                stopped += 1
            except Exception as e:
                logger.error(
                    "stop_all_error",
                    profile_id=profile_id,
                    error=str(e),
                )

        return stopped

    async def shutdown(self) -> None:
        """Shutdown the Playwright manager and close all resources."""
        # Stop all running profiles
        await self.stop_all()

        # Close Playwright
        if self._playwright:
            await self._playwright.stop()
            self._playwright = None
            logger.info("playwright_shutdown")

    async def get_context(self, profile_id: str) -> BrowserContext | None:
        """
        Get the browser context for a running profile.

        Args:
            profile_id: Profile UUID

        Returns:
            BrowserContext if profile is running, None otherwise
        """
        return self._contexts.get(profile_id)

    async def export_storage_state(
        self,
        profile_id: str,
        export_path: str | None = None,
    ) -> dict[str, Any]:
        """
        Export storage state (cookies, localStorage, sessionStorage) from a running profile.

        Args:
            profile_id: Profile UUID
            export_path: Optional path to save the state file

        Returns:
            Storage state dict

        Raises:
            ProfileNotRunningError: If profile isn't running
        """
        context = self._contexts.get(profile_id)
        if not context:
            raise ProfileNotRunningError(f"Profile {profile_id} is not running")

        # Export storage state
        if export_path:
            state = await context.storage_state(path=export_path)
            logger.info(
                "storage_state_exported",
                profile_id=profile_id,
                path=export_path,
            )
        else:
            state = await context.storage_state()
            logger.info(
                "storage_state_exported",
                profile_id=profile_id,
            )

        return state

    async def get_cookies(self, profile_id: str, urls: list[str] | None = None) -> list[dict[str, Any]]:
        """
        Get cookies from a running profile.

        Args:
            profile_id: Profile UUID
            urls: Optional list of URLs to filter cookies for

        Returns:
            List of cookie dicts

        Raises:
            ProfileNotRunningError: If profile isn't running
        """
        context = self._contexts.get(profile_id)
        if not context:
            raise ProfileNotRunningError(f"Profile {profile_id} is not running")

        if urls:
            cookies = await context.cookies(urls)
        else:
            cookies = await context.cookies()

        logger.info(
            "cookies_retrieved",
            profile_id=profile_id,
            count=len(cookies),
        )

        return cookies

    async def add_cookies(self, profile_id: str, cookies: list[dict[str, Any]]) -> int:
        """
        Add cookies to a running profile.

        Args:
            profile_id: Profile UUID
            cookies: List of cookie dicts

        Returns:
            Number of cookies added

        Raises:
            ProfileNotRunningError: If profile isn't running
        """
        context = self._contexts.get(profile_id)
        if not context:
            raise ProfileNotRunningError(f"Profile {profile_id} is not running")

        await context.add_cookies(cookies)

        logger.info(
            "cookies_added",
            profile_id=profile_id,
            count=len(cookies),
        )

        return len(cookies)

    async def clear_cookies(self, profile_id: str) -> None:
        """
        Clear all cookies from a running profile.

        Args:
            profile_id: Profile UUID

        Raises:
            ProfileNotRunningError: If profile isn't running
        """
        context = self._contexts.get(profile_id)
        if not context:
            raise ProfileNotRunningError(f"Profile {profile_id} is not running")

        await context.clear_cookies()

        logger.info(
            "cookies_cleared",
            profile_id=profile_id,
        )

    async def _setup_browser_logging(
        self,
        context: BrowserContext,
        profile_id: str,
        run_id: str,
    ) -> None:
        """
        Set up browser event listeners to capture DevTools logs.

        Captures:
        - Console messages (log, info, warn, error, debug)
        - Page errors (uncaught JavaScript exceptions)
        - Network requests and responses
        - Navigation events
        """
        # Helper to safely log without blocking
        def create_console_handler():
            async def handle_console(msg: ConsoleMessage):
                try:
                    # Get message text
                    text = msg.text

                    # Get location info if available
                    location = msg.location
                    url = location.get("url") if location else None
                    line = location.get("lineNumber") if location else None
                    column = location.get("columnNumber") if location else None

                    row_id = await BrowserLogsRepository.add_console_log(
                        run_id=run_id,
                        profile_id=profile_id,
                        level=msg.type,  # log, info, warn, error, debug
                        message=text,
                        url=url,
                        line_number=line,
                        column_number=column,
                    )
                    logger.info(
                        "console_log_captured",
                        run_id=run_id,
                        level=msg.type,
                        message=text[:100] if text else None,
                        row_id=row_id,
                    )
                except Exception as e:
                    import traceback
                    logger.error(
                        "console_log_capture_error",
                        error=str(e),
                        error_type=type(e).__name__,
                        traceback=traceback.format_exc(),
                    )

            return handle_console

        def create_page_error_handler():
            async def handle_page_error(error: Error):
                try:
                    row_id = await BrowserLogsRepository.add_page_error(
                        run_id=run_id,
                        profile_id=profile_id,
                        message=str(error),
                        stack_trace=error.stack if hasattr(error, 'stack') else None,
                    )
                    logger.info("page_error_captured", run_id=run_id, row_id=row_id)
                except Exception as e:
                    import traceback
                    logger.error("page_error_capture_error", error=str(e), traceback=traceback.format_exc())

            return handle_page_error

        def create_request_handler():
            async def handle_request(request: Request):
                try:
                    # Store request start time for duration calculation
                    request_id = f"{request.url}_{id(request)}"
                    self._request_times[request_id] = datetime.now(timezone.utc).timestamp() * 1000

                    row_id = await BrowserLogsRepository.add_network_request(
                        run_id=run_id,
                        profile_id=profile_id,
                        url=request.url,
                        method=request.method,
                        resource_type=request.resource_type,
                        headers=dict(request.headers) if request.headers else None,
                        post_data=request.post_data[:1000] if request.post_data else None,
                        request_id=request_id,
                    )
                    # Only log first request as info, rest as debug to reduce noise
                    logger.debug("network_request_captured", url=request.url[:80], row_id=row_id)
                except Exception as e:
                    import traceback
                    logger.error("request_capture_error", error=str(e), url=request.url[:80], traceback=traceback.format_exc())

            return handle_request

        def create_response_handler():
            async def handle_response(response: Response):
                try:
                    request = response.request
                    request_id = f"{request.url}_{id(request)}"

                    # Calculate duration
                    start_time = self._request_times.pop(request_id, None)
                    duration_ms = None
                    if start_time:
                        duration_ms = int(datetime.now(timezone.utc).timestamp() * 1000 - start_time)

                    # Try to get response size
                    size_bytes = None
                    try:
                        headers = response.headers
                        if "content-length" in headers:
                            size_bytes = int(headers["content-length"])
                    except:
                        pass

                    row_id = await BrowserLogsRepository.add_network_response(
                        run_id=run_id,
                        profile_id=profile_id,
                        url=response.url,
                        method=request.method,
                        status_code=response.status,
                        resource_type=request.resource_type,
                        size_bytes=size_bytes,
                        duration_ms=duration_ms,
                        headers=dict(response.headers) if response.headers else None,
                        request_id=request_id,
                    )
                    logger.debug("network_response_captured", url=response.url[:80], status=response.status, row_id=row_id)
                except Exception as e:
                    import traceback
                    logger.error("response_capture_error", error=str(e), traceback=traceback.format_exc())

            return handle_response

        def create_request_failed_handler():
            async def handle_request_failed(request: Request):
                try:
                    failure = request.failure
                    error_text = failure if failure else "Unknown failure"

                    row_id = await BrowserLogsRepository.add_network_failure(
                        run_id=run_id,
                        profile_id=profile_id,
                        url=request.url,
                        method=request.method,
                        error_text=error_text,
                        resource_type=request.resource_type,
                    )
                    logger.info("network_failure_captured", url=request.url[:80], error=error_text, row_id=row_id)
                except Exception as e:
                    import traceback
                    logger.error("request_failed_capture_error", error=str(e), traceback=traceback.format_exc())

            return handle_request_failed

        # Get the current event loop for use in callbacks
        loop = asyncio.get_event_loop()

        # Set up page handlers for existing and new pages
        def setup_page_handlers(page: Page):
            """Attach event handlers to a page."""
            def safe_text(text: str | None, max_len: int = 50) -> str | None:
                """Safely encode text for logging, handling unicode characters."""
                if text is None:
                    return None
                try:
                    # Try to encode to ASCII, replacing non-ASCII characters
                    return text[:max_len].encode('ascii', 'replace').decode('ascii')
                except Exception:
                    return "[encoding error]"

            def on_console(msg):
                try:
                    logger.info("console_event_fired", level=msg.type, text=safe_text(msg.text))
                except Exception:
                    pass  # Ignore logging errors
                try:
                    loop.create_task(create_console_handler()(msg))
                except Exception as e:
                    logger.error("console_task_creation_failed", error=str(e))

            def on_pageerror(err):
                try:
                    logger.info("pageerror_event_fired", error=safe_text(str(err), 100))
                except Exception:
                    pass  # Ignore logging errors
                try:
                    loop.create_task(create_page_error_handler()(err))
                except Exception as e:
                    logger.error("pageerror_task_creation_failed", error=str(e))

            def on_request(req):
                # Don't log every request event to avoid noise, just create the task
                try:
                    loop.create_task(create_request_handler()(req))
                except Exception as e:
                    logger.error("request_task_creation_failed", error=str(e))

            def on_response(res):
                try:
                    loop.create_task(create_response_handler()(res))
                except Exception as e:
                    logger.error("response_task_creation_failed", error=str(e))

            def on_requestfailed(req):
                logger.info("requestfailed_event_fired", url=req.url[:80])
                try:
                    loop.create_task(create_request_failed_handler()(req))
                except Exception as e:
                    logger.error("requestfailed_task_creation_failed", error=str(e))

            page.on("console", on_console)
            page.on("pageerror", on_pageerror)
            page.on("request", on_request)
            page.on("response", on_response)
            page.on("requestfailed", on_requestfailed)

            # Log navigation
            async def log_navigation(url: str):
                try:
                    row_id = await BrowserLogsRepository.add_navigation(
                        run_id=run_id,
                        profile_id=profile_id,
                        url=url,
                    )
                    logger.info("navigation_captured", url=url[:80], run_id=run_id, row_id=row_id)
                except Exception as e:
                    import traceback
                    logger.error("navigation_capture_error", error=str(e), traceback=traceback.format_exc())

            page.on("framenavigated", lambda frame: asyncio.create_task(log_navigation(frame.url)) if frame == page.main_frame else None)

        # Attach handlers to existing pages
        for page in context.pages:
            setup_page_handlers(page)

        # Attach handlers to new pages
        context.on("page", setup_page_handlers)

        # Write a test entry to verify database connectivity
        try:
            test_row_id = await BrowserLogsRepository.add_navigation(
                run_id=run_id,
                profile_id=profile_id,
                url="about:blank",
                navigation_type="logging_initialized",
            )
            logger.info(
                "browser_logging_enabled",
                profile_id=profile_id,
                run_id=run_id,
                existing_pages=len(context.pages),
                test_row_id=test_row_id,
            )
        except Exception as e:
            import traceback
            logger.error(
                "browser_logging_init_failed",
                profile_id=profile_id,
                run_id=run_id,
                error=str(e),
                traceback=traceback.format_exc(),
            )

    def _build_launch_options(
        self,
        profile: Profile,
        headless: bool,
        proxy: dict[str, Any] | None,
    ) -> dict[str, Any]:
        """Build Playwright launch options from profile config."""
        options: dict[str, Any] = {
            "headless": headless,
            # Use bundled Chromium by default (no channel specified)
            # Can be overridden via config["channel"] = "chrome" to use installed Chrome
        }

        # Add storage_state if configured (for session restore)
        config = profile.config_json or {}
        if "storage_state" in config:
            from pathlib import Path
            storage_path = Path(config["storage_state"])
            if storage_path.exists():
                options["storage_state"] = str(storage_path)
                logger.info(
                    "storage_state_applied",
                    profile_id=profile.id,
                    path=str(storage_path),
                )

        # Allow channel override (e.g., "chrome" to use installed Chrome)
        if "channel" in config:
            options["channel"] = config["channel"]

        if "viewport" in config:
            vp = config["viewport"]
            options["viewport"] = {
                "width": int(vp.get("width", 1920)),
                "height": int(vp.get("height", 1080)),
            }
            # Device scale factor (device pixel ratio)
            if vp.get("devicePixelRatio"):
                options["device_scale_factor"] = float(vp["devicePixelRatio"])

        if "locale" in config:
            options["locale"] = config["locale"]

        if "timezone_id" in config:
            options["timezone_id"] = config["timezone_id"]

        if "geolocation" in config:
            geo = config["geolocation"]
            # Only set geolocation if enabled and has valid coordinates
            if geo.get("enabled") and geo.get("latitude") is not None and geo.get("longitude") is not None:
                options["geolocation"] = {
                    "latitude": float(geo["latitude"]),
                    "longitude": float(geo["longitude"]),
                    "accuracy": float(geo.get("accuracy", 100)),
                }
                # Grant geolocation permission when setting location
                options["permissions"] = options.get("permissions", []) + ["geolocation"]

        # Handle proxy
        if proxy:
            options["proxy"] = {
                "server": proxy.get("server"),
            }
            if "username" in proxy:
                options["proxy"]["username"] = proxy["username"]
            if "password" in proxy:
                options["proxy"]["password"] = proxy["password"]
        elif config.get("proxy"):
            options["proxy"] = config["proxy"]

        # User agent override
        if "user_agent" in config:
            options["user_agent"] = config["user_agent"]

        # Permissions
        if "permissions" in config:
            options["permissions"] = config["permissions"]

        # Extra HTTP headers
        if "extra_http_headers" in config:
            options["extra_http_headers"] = config["extra_http_headers"]

        # Suppress Chromium "Google API keys are missing" warning
        options["env"] = {
            **os.environ,
            "GOOGLE_API_KEY": os.environ.get("GOOGLE_API_KEY", "no-key"),
            "GOOGLE_DEFAULT_CLIENT_ID": os.environ.get("GOOGLE_DEFAULT_CLIENT_ID", "no-client"),
            "GOOGLE_DEFAULT_CLIENT_SECRET": os.environ.get("GOOGLE_DEFAULT_CLIENT_SECRET", "no-secret"),
        }

        # Args for Chromium (start with any user-defined args)
        args = list(config.get("chromium_args", []))

        # Anti-detection args - always add these to help hide automation
        anti_detect_args = [
            "--disable-features=AutomationControlled,MediaRouter",  # Alternative flag + disable MediaRouter
            "--no-first-run",  # Disable first run experience
            "--no-default-browser-check",  # Disable default browser check
            "--disable-background-networking",  # Suppress Google API key warnings
            "--disable-client-side-phishing-detection",  # Disable phishing detection (needs API)
            "--disable-sync",  # Disable sync (needs API)
            "--disable-translate",  # Disable translate (needs API)
            "--disable-component-update",  # Disable component updates
        ]
        for arg in anti_detect_args:
            if arg not in args:
                args.append(arg)

        # CRITICAL: Remove Playwright's problematic default flags
        # --enable-automation: causes "Chrome is being controlled" infobar
        # --no-sandbox: causes "unsupported command-line flag" warning
        options["ignore_default_args"] = ["--enable-automation", "--no-sandbox"]

        # Load extensions if configured
        extensions = config.get("extensions", [])
        if extensions:
            # Extension paths should be comma-separated for --load-extension
            extension_paths = []
            for ext in extensions:
                if isinstance(ext, str):
                    extension_paths.append(ext)
                elif isinstance(ext, dict) and ext.get("path") and ext.get("enabled", True):
                    extension_paths.append(ext["path"])

            if extension_paths:
                args.append(f"--load-extension={','.join(extension_paths)}")
                args.append("--disable-extensions-except=" + ",".join(extension_paths))
                logger.info(
                    "extensions_configured",
                    profile_id=profile.id,
                    count=len(extension_paths),
                )

        if args:
            options["args"] = args

        # Ignore HTTPS errors (for testing)
        if config.get("ignore_https_errors"):
            options["ignore_https_errors"] = True

        return options

    async def _inject_anti_detection(
        self,
        context: BrowserContext,
        policy_id: str | None,
        profile_id: str,
        config_techniques: dict[str, Any] | None = None,
        advanced_config: dict[str, Any] | None = None,
    ) -> None:
        """
        Inject anti-detection script into the browser context.

        Args:
            context: Playwright browser context
            policy_id: Anti-detection policy UUID (optional)
            profile_id: Profile UUID (for logging)
            config_techniques: Fingerprint settings from profile config (optional)
            advanced_config: Advanced anti-detection features config (optional)
        """
        try:
            seed = None
            techniques = {}
            aggressiveness = "balanced"

            # Fetch the policy if provided
            if policy_id:
                policy = await AntiDetectionPolicyRepository.get_by_id(policy_id)

                if policy and policy.enabled:
                    seed = policy.seed
                    techniques = policy.techniques or {}
                    aggressiveness = policy.aggressiveness
                elif policy and not policy.enabled:
                    logger.info(
                        "anti_detection_policy_disabled",
                        profile_id=profile_id,
                        policy_id=policy_id,
                    )

            # Merge with config techniques (config takes precedence)
            if config_techniques:
                # Convert profile config format to techniques format
                if "canvas" in config_techniques:
                    techniques["canvas"] = config_techniques["canvas"]
                if "webgl" in config_techniques:
                    techniques["webgl"] = config_techniques["webgl"]
                if "audio" in config_techniques:
                    techniques["audio"] = config_techniques["audio"]
                if "navigator" in config_techniques:
                    nav = config_techniques["navigator"]
                    # Get languages array and derive singular language from first element
                    languages = nav.get("languages", ["en-US", "en"])
                    language = languages[0] if languages else "en-US"
                    techniques["navigator"] = {
                        "enabled": True,
                        "hide_webdriver": True,
                        "platform_override": "platform" in nav,
                        "platform": nav.get("platform", "Win32"),
                        "hardware_concurrency_override": "hardware_concurrency" in nav,
                        "hardware_concurrency": nav.get("hardware_concurrency", 8),
                        "device_memory_override": "device_memory" in nav,
                        "device_memory": nav.get("device_memory", 8),
                        "language_override": "languages" in nav,
                        "language": language,
                        "languages": languages,
                        "do_not_track": nav.get("do_not_track", False),
                    }
                if "webrtc" in config_techniques:
                    techniques["webrtc"] = config_techniques["webrtc"]
                if "fonts" in config_techniques:
                    fonts = config_techniques["fonts"]
                    # Transform masking_enabled to enabled for script generator
                    techniques["fonts"] = {
                        "enabled": fonts.get("enabled", fonts.get("masking_enabled", False)),
                        "allowed_fonts": fonts.get("allowed_fonts", []),
                        "font_count": fonts.get("font_count"),
                        "unicode_glyphs_protection": fonts.get("unicode_glyphs_protection", False),
                    }
                if "media" in config_techniques:
                    media = config_techniques["media"]
                    # Transform mask_devices to enabled for script generator
                    techniques["media"] = {
                        "enabled": media.get("enabled", media.get("mask_devices", False)),
                        "microphones": media.get("microphones", 1),
                        "cameras": media.get("cameras", 1),
                        "speakers": media.get("speakers", 1),
                    }
                if "clientrects" in config_techniques:
                    techniques["clientrects"] = config_techniques["clientrects"]
                if "geolocation" in config_techniques:
                    techniques["geolocation"] = config_techniques["geolocation"]

                # Use fingerprint seed from config if available
                if config_techniques.get("fingerprint_seed"):
                    seed = config_techniques["fingerprint_seed"]

            # If no techniques and no advanced config, return early
            if not techniques and not advanced_config:
                logger.info(
                    "no_anti_detection_techniques",
                    profile_id=profile_id,
                )
                return

            # Generate the anti-detection script (with advanced features if provided)
            script = generate_anti_detect_script(
                seed=seed,
                techniques=techniques,
                advanced_config=advanced_config,
                aggressiveness=aggressiveness,
            )

            # Inject the script to run before any page scripts (for future pages)
            await context.add_init_script(script)

            # Also evaluate on any existing pages (persistent context may have pages from previous sessions)
            existing_pages = context.pages
            if existing_pages:
                for page in existing_pages:
                    try:
                        await page.evaluate(script)
                        logger.debug(
                            "anti_detection_evaluated_on_existing_page",
                            profile_id=profile_id,
                            page_url=page.url,
                        )
                    except Exception as page_err:
                        logger.warning(
                            "anti_detection_evaluation_failed_on_page",
                            profile_id=profile_id,
                            page_url=page.url,
                            error=str(page_err),
                        )

            # Count enabled advanced features
            advanced_count = 0
            if advanced_config:
                advanced_count = sum(
                    1 for k, v in advanced_config.items()
                    if isinstance(v, dict) and v.get("enabled", False)
                )

            logger.info(
                "anti_detection_injected",
                profile_id=profile_id,
                policy_id=policy_id,
                seed=seed,
                aggressiveness=aggressiveness,
                script_size=len(script),
                techniques_count=len(techniques),
                advanced_features_count=advanced_count,
                existing_pages_count=len(existing_pages) if existing_pages else 0,
            )

        except Exception as e:
            logger.error(
                "anti_detection_injection_failed",
                profile_id=profile_id,
                policy_id=policy_id,
                error=str(e),
            )
            # Don't fail the launch, just log the error

    async def _inject_profile_name_title(
        self,
        context: BrowserContext,
        profile_name: str,
    ) -> None:
        """
        Inject script to show profile name in browser window title.

        This prepends the profile name to the document title on all pages.

        Args:
            context: Playwright browser context
            profile_name: Profile name to display
        """
        escaped_name = json.dumps(profile_name)

        script = f"""
        (function() {{
            'use strict';
            const PROFILE_NAME = {escaped_name};
            const PREFIX = '[' + PROFILE_NAME + '] ';

            // Function to update title
            function updateTitle() {{
                if (!document.title.startsWith(PREFIX)) {{
                    const baseTitle = document.title.replace(/^\\[.*?\\]\\s*/, '');
                    document.title = PREFIX + (baseTitle || 'New Tab');
                }}
            }}

            // Update title immediately
            updateTitle();

            // Watch for title changes
            const titleObserver = new MutationObserver(function(mutations) {{
                updateTitle();
            }});

            // Observe the title element
            const titleElement = document.querySelector('title');
            if (titleElement) {{
                titleObserver.observe(titleElement, {{ childList: true, characterData: true, subtree: true }});
            }}

            // Also observe head for title element being added
            const headObserver = new MutationObserver(function(mutations) {{
                const titleEl = document.querySelector('title');
                if (titleEl) {{
                    titleObserver.observe(titleEl, {{ childList: true, characterData: true, subtree: true }});
                    updateTitle();
                }}
            }});

            if (document.head) {{
                headObserver.observe(document.head, {{ childList: true }});
            }}

            // Fallback: periodically check title
            setInterval(updateTitle, 1000);

            // Mark as loaded
            window.__sb_profile_title_injected = true;
        }})();
        """

        try:
            # Inject for future pages
            await context.add_init_script(script)

            # Also apply to existing pages
            for page in context.pages:
                try:
                    await page.evaluate(script)
                except Exception:
                    pass

            logger.info(
                "profile_name_title_injected",
                profile_name=profile_name,
            )
        except Exception as e:
            logger.warning(
                "profile_name_title_injection_failed",
                profile_name=profile_name,
                error=str(e),
            )


# Global manager instance (singleton)
_manager: PlaywrightManager | None = None


def get_playwright_manager() -> PlaywrightManager:
    """Get the global PlaywrightManager instance."""
    global _manager
    if _manager is None:
        _manager = PlaywrightManager()
    return _manager


async def shutdown_playwright_manager() -> None:
    """Shutdown the global PlaywrightManager."""
    global _manager
    if _manager:
        await _manager.shutdown()
        _manager = None
