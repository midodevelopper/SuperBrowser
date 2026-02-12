"""
Multi-Platform Batch Testing Service

Provides automated fingerprint testing across multiple platforms/URLs.
Tests profiles against various fingerprint detection sites with fallback support.
"""

import asyncio
from typing import Any
from dataclasses import dataclass, field
from enum import Enum

import structlog

logger = structlog.get_logger(__name__)


class TestPlatform(str, Enum):
    """Available testing platforms."""

    # Primary platforms
    BROWSERLEAKS_JS = "browserleaks_js"
    BROWSERLEAKS_CANVAS = "browserleaks_canvas"
    BROWSERLEAKS_WEBGL = "browserleaks_webgl"
    BROWSERLEAKS_WEBRTC = "browserleaks_webrtc"
    PIXELSCAN = "pixelscan"
    CREEPJS = "creepjs"
    IPHEY = "iphey"
    INCOLUMITAS = "incolumitas"
    # New platforms
    AMIUNIQUE = "amiunique"
    COVERYOURTRACKS = "coveryourtracks"
    WHOER = "whoer"
    FINGERPRINTJS = "fingerprintjs"
    BROWSERSCAN = "browserscan"
    SANNYSOFT = "sannysoft"


@dataclass
class TestPlatformConfig:
    """Configuration for a test platform."""

    id: TestPlatform
    name: str
    url: str
    description: str
    timeout_seconds: int = 30
    requires_interaction: bool = False
    fallback_group: int = 1  # Lower number = higher priority


# Define test platforms with fallback groups
TEST_PLATFORMS: list[TestPlatformConfig] = [
    # Group 1: Primary (most reliable)
    TestPlatformConfig(
        id=TestPlatform.BROWSERLEAKS_JS,
        name="BrowserLeaks JavaScript",
        url="https://browserleaks.com/javascript",
        description="Comprehensive JavaScript fingerprint check",
        timeout_seconds=30,
        fallback_group=1,
    ),
    TestPlatformConfig(
        id=TestPlatform.BROWSERLEAKS_CANVAS,
        name="BrowserLeaks Canvas",
        url="https://browserleaks.com/canvas",
        description="Canvas fingerprint detection",
        timeout_seconds=30,
        fallback_group=1,
    ),
    TestPlatformConfig(
        id=TestPlatform.BROWSERLEAKS_WEBGL,
        name="BrowserLeaks WebGL",
        url="https://browserleaks.com/webgl",
        description="WebGL fingerprint detection",
        timeout_seconds=30,
        fallback_group=1,
    ),
    # Group 2: Secondary (good alternatives)
    TestPlatformConfig(
        id=TestPlatform.PIXELSCAN,
        name="PixelScan",
        url="https://pixelscan.net/",
        description="Bot detection score check",
        timeout_seconds=45,
        fallback_group=2,
    ),
    TestPlatformConfig(
        id=TestPlatform.CREEPJS,
        name="CreepJS",
        url="https://abrahamjuliot.github.io/creepjs/",
        description="Advanced fingerprint analysis",
        timeout_seconds=60,
        requires_interaction=False,
        fallback_group=2,
    ),
    # Group 3: Tertiary (more specialized)
    TestPlatformConfig(
        id=TestPlatform.BROWSERLEAKS_WEBRTC,
        name="BrowserLeaks WebRTC",
        url="https://browserleaks.com/webrtc",
        description="WebRTC leak detection",
        timeout_seconds=30,
        fallback_group=3,
    ),
    TestPlatformConfig(
        id=TestPlatform.IPHEY,
        name="Iphey",
        url="https://iphey.com/",
        description="Browser consistency check",
        timeout_seconds=45,
        fallback_group=3,
    ),
    # Group 4: Additional (if others fail)
    TestPlatformConfig(
        id=TestPlatform.INCOLUMITAS,
        name="Incolumitas Bot Detection",
        url="https://bot.incolumitas.com/",
        description="Bot detection test",
        timeout_seconds=45,
        fallback_group=4,
    ),
    # Group 5: New comprehensive platforms
    TestPlatformConfig(
        id=TestPlatform.AMIUNIQUE,
        name="AmIUnique",
        url="https://amiunique.org/fingerprint",
        description="Browser fingerprint uniqueness analysis",
        timeout_seconds=45,
        fallback_group=2,
    ),
    TestPlatformConfig(
        id=TestPlatform.COVERYOURTRACKS,
        name="Cover Your Tracks (EFF)",
        url="https://coveryourtracks.eff.org/",
        description="EFF tracking protection test",
        timeout_seconds=60,
        requires_interaction=True,  # Needs click to start test
        fallback_group=3,
    ),
    TestPlatformConfig(
        id=TestPlatform.WHOER,
        name="Whoer",
        url="https://whoer.net/",
        description="IP, WebRTC, timezone and anonymity check",
        timeout_seconds=45,
        fallback_group=2,
    ),
    TestPlatformConfig(
        id=TestPlatform.FINGERPRINTJS,
        name="FingerprintJS Demo",
        url="https://fingerprint.com/demo/",
        description="Professional fingerprint detection demo",
        timeout_seconds=45,
        fallback_group=2,
    ),
    TestPlatformConfig(
        id=TestPlatform.BROWSERSCAN,
        name="BrowserScan",
        url="https://www.browserscan.net/",
        description="Comprehensive browser fingerprint and bot detection",
        timeout_seconds=60,
        fallback_group=2,
    ),
    TestPlatformConfig(
        id=TestPlatform.SANNYSOFT,
        name="Sannysoft Antibot",
        url="https://bot.sannysoft.com/",
        description="Bot detection and automation test suite",
        timeout_seconds=30,
        fallback_group=2,
    ),
]

PLATFORMS_BY_ID: dict[TestPlatform, TestPlatformConfig] = {p.id: p for p in TEST_PLATFORMS}


@dataclass
class PlatformTestResult:
    """Result from testing a single platform."""

    platform_id: str
    platform_name: str
    url: str
    success: bool
    error: str | None = None
    # Collected data
    script_loaded: bool = False
    navigator_overridden: bool = False
    webgl_poisoned: bool = False
    canvas_protected: bool = False
    audio_protected: bool = False
    media_protected: bool = False
    # Raw collected values
    collected_data: dict[str, Any] = field(default_factory=dict)
    # Timing
    duration_ms: int = 0


@dataclass
class BatchTestResult:
    """Result from batch testing across multiple platforms."""

    profile_id: str
    profile_name: str
    total_platforms: int
    successful_platforms: int
    failed_platforms: int
    platform_results: list[PlatformTestResult]
    # Aggregated scores
    overall_protection_score: float = 0.0
    script_loaded_count: int = 0
    navigator_override_count: int = 0
    webgl_protection_count: int = 0
    canvas_protection_count: int = 0
    audio_protection_count: int = 0
    media_protection_count: int = 0


class BatchTestingService:
    """Service for multi-platform batch testing."""

    @staticmethod
    def get_available_platforms() -> list[TestPlatformConfig]:
        """Get all available test platforms."""
        return TEST_PLATFORMS

    @staticmethod
    def get_platforms_by_group(group: int) -> list[TestPlatformConfig]:
        """Get platforms in a specific fallback group."""
        return [p for p in TEST_PLATFORMS if p.fallback_group == group]

    @staticmethod
    def get_platform_by_id(platform_id: str) -> TestPlatformConfig | None:
        """Get platform config by ID."""
        try:
            return PLATFORMS_BY_ID.get(TestPlatform(platform_id))
        except ValueError:
            return None

    @staticmethod
    async def test_single_platform(
        page,
        platform: TestPlatformConfig,
    ) -> PlatformTestResult:
        """
        Test a profile on a single platform.

        Args:
            page: Playwright page object
            platform: Platform configuration

        Returns:
            PlatformTestResult: Test results for this platform
        """
        import time

        start_time = time.time()
        result = PlatformTestResult(
            platform_id=platform.id.value,
            platform_name=platform.name,
            url=platform.url,
            success=False,
        )

        try:
            # Navigate to the platform
            await page.goto(platform.url, wait_until='networkidle', timeout=platform.timeout_seconds * 1000)
            await asyncio.sleep(3)  # Wait for page to settle

            # Check protection flags
            try:
                result.script_loaded = await page.evaluate('window.__sb_anti_detect_loaded || false')
                result.navigator_overridden = await page.evaluate('window.__sb_navigator_overridden || false')
                result.webgl_poisoned = await page.evaluate('window.__sb_webgl_poisoned || false')
                result.canvas_protected = await page.evaluate('window.__sb_canvas_poisoned || false')
                result.audio_protected = await page.evaluate('window.__sb_audio_poisoned || false')
                result.media_protected = await page.evaluate('window.__sb_media_masked || false')
            except Exception:
                pass

            # Collect basic fingerprint data
            try:
                result.collected_data = await page.evaluate('''() => {
                    return {
                        userAgent: navigator.userAgent,
                        platform: navigator.platform,
                        languages: navigator.languages,
                        hardwareConcurrency: navigator.hardwareConcurrency,
                        deviceMemory: navigator.deviceMemory,
                        webdriver: navigator.webdriver,
                        screenWidth: screen.width,
                        screenHeight: screen.height,
                        timezone: Intl.DateTimeFormat().resolvedOptions().timeZone,
                    };
                }''')
            except Exception as e:
                result.collected_data = {"error": str(e)}

            result.success = True

        except asyncio.TimeoutError:
            result.error = f"Timeout after {platform.timeout_seconds}s"
        except Exception as e:
            result.error = str(e)

        result.duration_ms = int((time.time() - start_time) * 1000)
        return result

    @staticmethod
    async def run_batch_test(
        profile_id: str,
        profile_name: str,
        page,
        platforms: list[TestPlatformConfig] | None = None,
        fallback_groups: list[int] | None = None,
        max_failures: int = 2,
    ) -> BatchTestResult:
        """
        Run batch tests across multiple platforms.

        Args:
            profile_id: Profile ID being tested
            profile_name: Profile name
            page: Playwright page object
            platforms: Specific platforms to test (or None for auto-selection)
            fallback_groups: Which fallback groups to use (default: [1, 2])
            max_failures: Max failures before trying next fallback group

        Returns:
            BatchTestResult: Aggregated results from all platforms
        """
        # Determine which platforms to test
        if platforms:
            test_platforms = platforms
        elif fallback_groups:
            test_platforms = []
            for group in fallback_groups:
                test_platforms.extend(BatchTestingService.get_platforms_by_group(group))
        else:
            # Default: groups 1 and 2
            test_platforms = [
                p for p in TEST_PLATFORMS
                if p.fallback_group in [1, 2]
            ]

        results: list[PlatformTestResult] = []
        failures_in_group = 0
        current_group = min(p.fallback_group for p in test_platforms) if test_platforms else 1

        for platform in test_platforms:
            # Check if we should skip to next group
            if platform.fallback_group > current_group:
                if failures_in_group >= max_failures:
                    logger.warning(
                        "batch_test_skipping_platform",
                        platform=platform.name,
                        reason="too_many_failures_in_previous_group",
                    )
                    continue
                current_group = platform.fallback_group
                failures_in_group = 0

            logger.info("batch_test_platform_start", platform=platform.name, url=platform.url)

            result = await BatchTestingService.test_single_platform(page, platform)
            results.append(result)

            if not result.success:
                failures_in_group += 1
                logger.warning(
                    "batch_test_platform_failed",
                    platform=platform.name,
                    error=result.error,
                )
            else:
                logger.info(
                    "batch_test_platform_success",
                    platform=platform.name,
                    duration_ms=result.duration_ms,
                )

        # Calculate aggregated results
        successful = [r for r in results if r.success]

        batch_result = BatchTestResult(
            profile_id=profile_id,
            profile_name=profile_name,
            total_platforms=len(results),
            successful_platforms=len(successful),
            failed_platforms=len(results) - len(successful),
            platform_results=results,
            script_loaded_count=sum(1 for r in successful if r.script_loaded),
            navigator_override_count=sum(1 for r in successful if r.navigator_overridden),
            webgl_protection_count=sum(1 for r in successful if r.webgl_poisoned),
            canvas_protection_count=sum(1 for r in successful if r.canvas_protected),
            audio_protection_count=sum(1 for r in successful if r.audio_protected),
            media_protection_count=sum(1 for r in successful if r.media_protected),
        )

        # Calculate overall protection score
        if successful:
            protection_checks = [
                batch_result.script_loaded_count,
                batch_result.navigator_override_count,
                batch_result.webgl_protection_count,
                batch_result.canvas_protection_count,
                batch_result.audio_protection_count,
                batch_result.media_protection_count,
            ]
            batch_result.overall_protection_score = (
                sum(protection_checks) / (len(successful) * 6) * 100
            )

        logger.info(
            "batch_test_complete",
            profile_id=profile_id,
            total=len(results),
            successful=len(successful),
            protection_score=f"{batch_result.overall_protection_score:.1f}%",
        )

        return batch_result
