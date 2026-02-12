"""
Cookie Robot Service

Automates profile warming by visiting sites to collect cookies and localStorage.
Simulates human browsing behavior to create realistic browser history.
Supports proxy configuration for privacy and geo-location.
"""

import asyncio
import random
from dataclasses import dataclass
from datetime import datetime
from typing import Any

import structlog
from playwright.async_api import BrowserContext, Page, Error as PlaywrightError

from src.db.cookie_robot_repository import (
    CookieRobotSiteRepository,
    CookieRobotRunRepository,
    CookieRobotSite,
    CookieRobotRun,
)
from src.db.profile_repository import ProfileRepository
from src.core.playwright_manager import PlaywrightManager

logger = structlog.get_logger(__name__)


@dataclass
class ProxyConfig:
    """Proxy configuration for cookie robot."""

    server: str  # e.g., "http://proxy.example.com:8080"
    username: str | None = None
    password: str | None = None
    bypass: str | None = None  # Comma-separated list of domains to bypass

    def to_playwright_proxy(self) -> dict[str, Any]:
        """Convert to Playwright proxy format."""
        proxy: dict[str, Any] = {"server": self.server}
        if self.username:
            proxy["username"] = self.username
        if self.password:
            proxy["password"] = self.password
        if self.bypass:
            proxy["bypass"] = self.bypass
        return proxy


class CookieRobotError(Exception):
    """Base exception for cookie robot errors."""
    pass


class ProfileNotFoundError(CookieRobotError):
    """Profile not found."""
    pass


class RunAlreadyActiveError(CookieRobotError):
    """A run is already active for this profile."""
    pass


class CookieRobot:
    """
    Cookie Robot - Automated profile warming service.

    Visits configured sites to:
    - Collect cookies (1st and 3rd party)
    - Create localStorage entries
    - Build realistic browsing history
    - Simulate human behavior
    """

    def __init__(self, playwright_manager: PlaywrightManager | None = None):
        self._manager = playwright_manager or PlaywrightManager()
        self._active_runs: dict[str, asyncio.Task] = {}  # run_id -> task

    async def warm_profile(
        self,
        profile_id: str,
        site_ids: list[str] | None = None,
        max_sites: int | None = None,
        headless: bool = True,
        proxy_config: ProxyConfig | dict[str, Any] | None = None,
        timeout_per_site: int = 30000,
    ) -> CookieRobotRun:
        """
        Start a profile warming run.

        Args:
            profile_id: Profile to warm
            site_ids: Specific sites to visit (None = use all enabled)
            max_sites: Maximum sites to visit (None = all)
            headless: Run browser in headless mode
            proxy_config: Optional proxy configuration for the warming session
            timeout_per_site: Timeout in ms for each site visit (default 30s)

        Returns:
            CookieRobotRun with initial status

        Raises:
            ProfileNotFoundError: If profile doesn't exist
            RunAlreadyActiveError: If a run is already in progress
        """
        # Check profile exists
        profile = await ProfileRepository.get_by_id(profile_id)
        if not profile:
            raise ProfileNotFoundError(f"Profile {profile_id} not found")

        # Check for existing active run
        existing = await CookieRobotRunRepository.get_active_run(profile_id)
        if existing:
            raise RunAlreadyActiveError(
                f"Run {existing.id} is already active for profile {profile_id}"
            )

        # Convert dict proxy to ProxyConfig if needed
        if isinstance(proxy_config, dict):
            proxy_config = ProxyConfig(
                server=proxy_config["server"],
                username=proxy_config.get("username"),
                password=proxy_config.get("password"),
                bypass=proxy_config.get("bypass"),
            )

        # Get sites to visit
        if site_ids:
            all_sites = await CookieRobotSiteRepository.get_all(enabled_only=True)
            sites = [s for s in all_sites if s.id in site_ids]
        else:
            sites = await CookieRobotSiteRepository.get_all(enabled_only=True)

        # Apply max limit
        if max_sites and len(sites) > max_sites:
            sites = random.sample(sites, max_sites)

        # Create run record
        run = await CookieRobotRunRepository.create(
            profile_id=profile_id,
            sites_total=len(sites),
        )

        # Start warming task in background
        task = asyncio.create_task(
            self._run_warming(
                run_id=run.id,
                profile=profile,
                sites=sites,
                headless=headless,
                proxy_config=proxy_config,
                timeout_per_site=timeout_per_site,
            )
        )
        self._active_runs[run.id] = task

        # Don't await - return immediately so caller can track progress
        logger.info(
            "cookie_robot_started",
            run_id=run.id,
            profile_id=profile_id,
            sites_count=len(sites),
            using_proxy=proxy_config is not None,
        )

        return run

    async def cancel_run(self, run_id: str) -> bool:
        """
        Cancel an active run.

        Args:
            run_id: Run ID to cancel

        Returns:
            True if cancelled
        """
        task = self._active_runs.get(run_id)
        if task and not task.done():
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass

            await CookieRobotRunRepository.update_status(run_id, "cancelled")
            del self._active_runs[run_id]

            logger.info("cookie_robot_cancelled", run_id=run_id)
            return True

        return False

    async def get_run_status(self, run_id: str) -> CookieRobotRun | None:
        """Get current run status."""
        return await CookieRobotRunRepository.get_by_id(run_id)

    @staticmethod
    async def verify_proxy(proxy_config: ProxyConfig | dict[str, Any]) -> dict[str, Any]:
        """
        Verify proxy connectivity by testing a connection.

        Args:
            proxy_config: Proxy configuration to test

        Returns:
            Dict with verification results:
                - success: bool
                - ip: str (detected IP if successful)
                - latency_ms: int (connection latency)
                - error: str (if failed)
        """
        import httpx

        if isinstance(proxy_config, dict):
            proxy_config = ProxyConfig(
                server=proxy_config["server"],
                username=proxy_config.get("username"),
                password=proxy_config.get("password"),
            )

        # Build proxy URL for httpx
        proxy_url = proxy_config.server
        if proxy_config.username and proxy_config.password:
            # Insert credentials into URL
            scheme_end = proxy_url.index("://")
            scheme = proxy_url[:scheme_end]
            rest = proxy_url[scheme_end + 3:]
            proxy_url = f"{scheme}://{proxy_config.username}:{proxy_config.password}@{rest}"

        start_time = datetime.utcnow()

        try:
            async with httpx.AsyncClient(
                proxy=proxy_url,
                timeout=httpx.Timeout(10.0),
            ) as client:
                # Use a simple IP detection service
                response = await client.get("https://api.ipify.org?format=json")
                response.raise_for_status()

                latency = (datetime.utcnow() - start_time).total_seconds() * 1000
                data = response.json()

                return {
                    "success": True,
                    "ip": data.get("ip", "unknown"),
                    "latency_ms": int(latency),
                    "proxy_server": proxy_config.server,
                }

        except httpx.ProxyError as e:
            return {
                "success": False,
                "error": f"Proxy error: {str(e)}",
                "proxy_server": proxy_config.server,
            }
        except httpx.TimeoutException:
            return {
                "success": False,
                "error": "Connection timeout",
                "proxy_server": proxy_config.server,
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "proxy_server": proxy_config.server,
            }

    async def _run_warming(
        self,
        run_id: str,
        profile: Any,
        sites: list[CookieRobotSite],
        headless: bool,
        proxy_config: ProxyConfig | None = None,
        timeout_per_site: int = 30000,
    ) -> None:
        """
        Execute the warming process.

        Args:
            run_id: Run ID for tracking
            profile: Profile model
            sites: Sites to visit
            headless: Headless mode flag
            proxy_config: Optional proxy configuration
            timeout_per_site: Timeout in ms for each site
        """
        context: BrowserContext | None = None

        try:
            # Mark as running
            await CookieRobotRunRepository.update_status(run_id, "running")

            # Prepare launch options with proxy if configured
            launch_options: dict[str, Any] = {}
            if proxy_config:
                launch_options["proxy"] = proxy_config.to_playwright_proxy()
                await CookieRobotRunRepository.append_log(run_id, {
                    "timestamp": int(datetime.utcnow().timestamp()),
                    "type": "proxy",
                    "message": f"Using proxy: {proxy_config.server}",
                })

            # Launch browser
            browser_run_id = await self._manager.launch_profile(
                profile=profile,
                headless=headless,
                **launch_options,
            )

            # Get context
            context = self._manager._contexts.get(profile.id)
            if not context:
                raise CookieRobotError("Failed to get browser context")

            # Log start
            await CookieRobotRunRepository.append_log(run_id, {
                "timestamp": int(datetime.utcnow().timestamp()),
                "type": "start",
                "message": f"Starting warming with {len(sites)} sites",
            })

            sites_visited = 0
            sites_failed = 0
            total_cookies = 0
            total_storage = 0

            # Visit each site
            for site in sites:
                try:
                    result = await self._visit_site(context, site, run_id, timeout_per_site)
                    sites_visited += 1
                    total_cookies += result.get("cookies", 0)
                    total_storage += result.get("storage", 0)

                    await CookieRobotRunRepository.update_progress(
                        run_id=run_id,
                        sites_visited=sites_visited,
                        sites_failed=sites_failed,
                        cookies_collected=total_cookies,
                        localstorage_items=total_storage,
                    )

                except asyncio.CancelledError:
                    raise
                except Exception as e:
                    sites_failed += 1
                    await CookieRobotRunRepository.append_log(run_id, {
                        "timestamp": int(datetime.utcnow().timestamp()),
                        "type": "error",
                        "site": site.name,
                        "url": site.url,
                        "error": str(e),
                    })
                    logger.warning(
                        "cookie_robot_site_failed",
                        run_id=run_id,
                        site=site.name,
                        error=str(e),
                    )

                # Random delay between sites (human-like)
                delay = random.uniform(1.0, 3.0)
                await asyncio.sleep(delay)

            # Complete
            await CookieRobotRunRepository.update_status(run_id, "completed")
            await CookieRobotRunRepository.append_log(run_id, {
                "timestamp": int(datetime.utcnow().timestamp()),
                "type": "complete",
                "message": f"Completed: {sites_visited} visited, {sites_failed} failed",
                "cookies": total_cookies,
                "storage": total_storage,
            })

            logger.info(
                "cookie_robot_completed",
                run_id=run_id,
                visited=sites_visited,
                failed=sites_failed,
                cookies=total_cookies,
            )

        except asyncio.CancelledError:
            logger.info("cookie_robot_cancelled_during_run", run_id=run_id)
            raise

        except Exception as e:
            await CookieRobotRunRepository.update_status(
                run_id, "failed", error_message=str(e)
            )
            logger.error(
                "cookie_robot_failed",
                run_id=run_id,
                error=str(e),
            )

        finally:
            # Stop browser
            try:
                await self._manager.stop_profile(profile.id)
            except Exception:
                pass

            # Clean up task reference
            if run_id in self._active_runs:
                del self._active_runs[run_id]

    async def _visit_site(
        self,
        context: BrowserContext,
        site: CookieRobotSite,
        run_id: str,
        timeout: int = 30000,
    ) -> dict[str, int]:
        """
        Visit a single site with human-like behavior.

        Args:
            context: Browser context
            site: Site configuration
            run_id: Run ID for logging
            timeout: Navigation timeout in milliseconds

        Returns:
            Dict with cookies and storage counts
        """
        page: Page | None = None

        try:
            # Create new page
            page = await context.new_page()

            # Navigate to site
            await page.goto(site.url, wait_until="domcontentloaded", timeout=timeout)

            await CookieRobotRunRepository.append_log(run_id, {
                "timestamp": int(datetime.utcnow().timestamp()),
                "type": "visit",
                "site": site.name,
                "url": site.url,
            })

            # Simulate browsing based on scroll_behavior
            await self._simulate_browsing(page, site)

            # Wait for site duration
            await asyncio.sleep(site.warm_duration_seconds)

            # Click elements if configured
            if site.click_elements:
                for selector in site.click_elements:
                    try:
                        element = await page.query_selector(selector)
                        if element:
                            await element.click()
                            await asyncio.sleep(random.uniform(0.5, 1.5))
                    except Exception:
                        pass  # Ignore click failures

            # Get cookie and storage counts
            cookies = await context.cookies()
            site_cookies = [c for c in cookies if site.url in c.get("domain", "")]

            # Try to get localStorage count
            storage_count = 0
            try:
                storage_count = await page.evaluate("() => localStorage.length")
            except Exception:
                pass

            return {
                "cookies": len(site_cookies),
                "storage": storage_count,
            }

        finally:
            if page:
                try:
                    await page.close()
                except Exception:
                    pass

    async def _simulate_browsing(
        self,
        page: Page,
        site: CookieRobotSite,
    ) -> None:
        """
        Simulate human browsing behavior.

        Args:
            page: Page to interact with
            site: Site configuration with scroll behavior
        """
        if site.scroll_behavior == "none":
            return

        # Define scroll parameters based on behavior
        scroll_configs = {
            "light": {"scrolls": 2, "distance": 300, "delay": 0.5},
            "medium": {"scrolls": 4, "distance": 500, "delay": 0.8},
            "heavy": {"scrolls": 8, "distance": 800, "delay": 1.0},
        }

        config = scroll_configs.get(site.scroll_behavior, scroll_configs["medium"])

        for _ in range(config["scrolls"]):
            try:
                # Random scroll distance with variance
                distance = config["distance"] + random.randint(-100, 100)

                await page.evaluate(f"window.scrollBy(0, {distance})")
                await asyncio.sleep(config["delay"] + random.uniform(-0.2, 0.3))

                # Occasionally scroll back up a bit (human behavior)
                if random.random() < 0.3:
                    await page.evaluate(f"window.scrollBy(0, -{distance // 2})")
                    await asyncio.sleep(0.3)

            except Exception:
                break  # Stop scrolling on error


# Singleton instance
_cookie_robot: CookieRobot | None = None


def get_cookie_robot() -> CookieRobot:
    """Get or create the singleton CookieRobot instance."""
    global _cookie_robot
    if _cookie_robot is None:
        _cookie_robot = CookieRobot()
    return _cookie_robot
