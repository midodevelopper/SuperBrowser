"""
NativeShim Client

Client for communicating with the NativeShim Windows Service.
Handles endpoint allocation, TLS configuration, and DNS resolver setup.

Implementation: M4 milestone
"""

import asyncio
from typing import Any

import httpx
import structlog

logger = structlog.get_logger(__name__)

# Default configuration
DEFAULT_BASE_URL = "http://127.0.0.1:10000"
DEFAULT_TIMEOUT = 10.0
MAX_RETRIES = 3
RETRY_DELAY = 1.0


class NativeShimError(Exception):
    """Base exception for NativeShim errors."""

    pass


class NativeShimConnectionError(NativeShimError):
    """Connection to NativeShim failed."""

    pass


class NativeShimClient:
    """
    Client for the NativeShim service.

    Communicates with the NativeShim Windows Service to:
    - Allocate per-profile proxy endpoints
    - Configure TLS/JA3 fingerprints
    - Set up DNS resolvers
    - Manage STUN/TURN interception
    """

    def __init__(
        self,
        base_url: str = DEFAULT_BASE_URL,
        token: str | None = None,
        timeout: float = DEFAULT_TIMEOUT,
    ) -> None:
        """
        Initialize the NativeShim client.

        Args:
            base_url: NativeShim control API base URL
            token: Authentication token
            timeout: Request timeout in seconds
        """
        self.base_url = base_url.rstrip("/")
        self.token = token
        self.timeout = timeout
        self._available: bool | None = None
        self._client: httpx.AsyncClient | None = None

    async def _get_client(self) -> httpx.AsyncClient:
        """Get or create the HTTP client."""
        if self._client is None or self._client.is_closed:
            headers = {}
            if self.token:
                headers["Authorization"] = f"Bearer {self.token}"

            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                timeout=self.timeout,
                headers=headers,
            )
        return self._client

    async def _request(
        self,
        method: str,
        path: str,
        json: dict | None = None,
        retry: bool = True,
    ) -> dict[str, Any]:
        """
        Make an HTTP request to the NativeShim service.

        Args:
            method: HTTP method
            path: Request path
            json: Request body
            retry: Whether to retry on failure

        Returns:
            Response JSON

        Raises:
            NativeShimConnectionError: If connection fails
            NativeShimError: For other errors
        """
        client = await self._get_client()
        retries = MAX_RETRIES if retry else 1

        for attempt in range(retries):
            try:
                response = await client.request(method, path, json=json)

                if response.status_code == 204:
                    return {}

                response.raise_for_status()
                return response.json()

            except httpx.ConnectError as e:
                if attempt < retries - 1:
                    logger.warning(
                        "nativeshim_connection_retry",
                        attempt=attempt + 1,
                        max_retries=retries,
                    )
                    await asyncio.sleep(RETRY_DELAY * (attempt + 1))
                else:
                    logger.error("nativeshim_connection_failed", error=str(e))
                    raise NativeShimConnectionError(
                        "Failed to connect to NativeShim service"
                    ) from e

            except httpx.HTTPStatusError as e:
                error_detail = {}
                try:
                    error_detail = e.response.json()
                except Exception:
                    pass

                logger.error(
                    "nativeshim_request_error",
                    status=e.response.status_code,
                    detail=error_detail,
                )
                raise NativeShimError(
                    f"NativeShim request failed: {error_detail.get('message', str(e))}"
                ) from e

            except Exception as e:
                logger.error("nativeshim_unexpected_error", error=str(e))
                raise NativeShimError(f"Unexpected error: {e}") from e

        raise NativeShimError("Request failed after all retries")

    async def check_availability(self) -> bool:
        """
        Check if the NativeShim service is available.

        Returns:
            bool: True if service is running and accessible
        """
        try:
            response = await self._request("GET", "/health", retry=False)
            self._available = response.get("status") == "healthy"
            logger.debug(
                "nativeshim_availability_check",
                available=self._available,
                version=response.get("version"),
            )
            return self._available
        except Exception as e:
            logger.debug("nativeshim_not_available", error=str(e))
            self._available = False
            return False

    async def allocate_endpoint(
        self,
        profile_id: str,
        tls_profile_id: str | None = None,
        dns_resolver_id: str | None = None,
        stun_config: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """
        Allocate a proxy endpoint for a profile.

        Args:
            profile_id: Profile identifier
            tls_profile_id: Optional TLS profile to apply
            dns_resolver_id: Optional DNS resolver to use
            stun_config: Optional STUN configuration

        Returns:
            dict: Endpoint information including port and proxy URL
        """
        logger.info(
            "nativeshim_endpoint_allocation_requested",
            profile_id=profile_id,
            tls_profile_id=tls_profile_id,
            dns_resolver_id=dns_resolver_id,
        )

        response = await self._request(
            "POST",
            "/endpoints",
            json={
                "profile_id": profile_id,
                "tls_profile_id": tls_profile_id,
                "dns_resolver_id": dns_resolver_id,
                "stun_config": stun_config,
            },
        )

        logger.info(
            "nativeshim_endpoint_allocated",
            profile_id=profile_id,
            endpoint_id=response.get("endpoint_id"),
            port=response.get("port"),
        )

        return response

    async def release_endpoint(self, profile_id: str) -> None:
        """
        Release a proxy endpoint for a profile.

        Args:
            profile_id: Profile identifier
        """
        logger.info(
            "nativeshim_endpoint_release_requested",
            profile_id=profile_id,
        )

        await self._request("DELETE", f"/endpoints/{profile_id}")

        logger.info(
            "nativeshim_endpoint_released",
            profile_id=profile_id,
        )

    async def get_endpoint(self, profile_id: str) -> dict[str, Any] | None:
        """
        Get the active endpoint for a profile.

        Args:
            profile_id: Profile identifier

        Returns:
            dict: Endpoint information or None if not found
        """
        try:
            return await self._request("GET", f"/endpoints/{profile_id}")
        except NativeShimError:
            return None

    async def list_endpoints(self) -> list[dict[str, Any]]:
        """
        List all active endpoints.

        Returns:
            list: List of endpoint information
        """
        response = await self._request("GET", "/endpoints")
        return response.get("endpoints", [])

    async def get_status(self) -> dict[str, Any]:
        """
        Get NativeShim service status.

        Returns:
            dict: Status information
        """
        try:
            return await self._request("GET", "/status")
        except NativeShimConnectionError:
            return {
                "running": False,
                "version": "not_running",
                "message": "NativeShim service is not running",
            }
        except Exception as e:
            return {
                "running": False,
                "version": "error",
                "message": str(e),
            }

    async def test_tls_profile(
        self,
        tls_profile_id: str,
        test_host: str = "ja3er.com",
    ) -> dict[str, Any]:
        """
        Test a TLS profile by performing a handshake.

        Args:
            tls_profile_id: TLS profile to test
            test_host: Host to test against

        Returns:
            dict: Test results including observed JA3
        """
        logger.info(
            "nativeshim_tls_test_requested",
            tls_profile_id=tls_profile_id,
            test_host=test_host,
        )

        return await self._request(
            "POST",
            "/test/tls",
            json={
                "tls_profile_id": tls_profile_id,
                "test_host": test_host,
            },
        )

    async def test_dns_resolver(
        self,
        dns_resolver_id: str,
        domain: str = "example.com",
        record_type: str = "A",
    ) -> dict[str, Any]:
        """
        Test a DNS resolver by performing a resolution.

        Args:
            dns_resolver_id: DNS resolver to test
            domain: Domain to resolve
            record_type: DNS record type

        Returns:
            dict: Test results including resolved addresses
        """
        logger.info(
            "nativeshim_dns_test_requested",
            dns_resolver_id=dns_resolver_id,
            domain=domain,
        )

        return await self._request(
            "POST",
            "/test/dns",
            json={
                "dns_resolver_id": dns_resolver_id,
                "domain": domain,
                "record_type": record_type,
            },
        )

    async def start_service(self) -> dict[str, Any]:
        """
        Start the NativeShim Windows service.

        Returns:
            dict: Start operation result
        """
        import subprocess
        import sys

        if sys.platform != "win32":
            return {
                "status": "error",
                "message": "Service control only available on Windows",
            }

        logger.info("nativeshim_start_service_requested")

        try:
            # Use sc.exe to start the service
            result = subprocess.run(
                ["sc", "start", "SuperBrowserNativeShim"],
                capture_output=True,
                text=True,
                timeout=30,
            )

            if result.returncode == 0:
                return {
                    "status": "starting",
                    "message": "Service start command issued",
                }
            else:
                return {
                    "status": "error",
                    "message": result.stderr or result.stdout,
                }

        except subprocess.TimeoutExpired:
            return {
                "status": "error",
                "message": "Service start timed out",
            }
        except Exception as e:
            return {
                "status": "error",
                "message": str(e),
            }

    async def stop_service(self) -> dict[str, Any]:
        """
        Stop the NativeShim Windows service.

        Returns:
            dict: Stop operation result
        """
        import subprocess
        import sys

        if sys.platform != "win32":
            return {
                "status": "error",
                "message": "Service control only available on Windows",
            }

        logger.info("nativeshim_stop_service_requested")

        try:
            result = subprocess.run(
                ["sc", "stop", "SuperBrowserNativeShim"],
                capture_output=True,
                text=True,
                timeout=30,
            )

            if result.returncode == 0:
                return {
                    "status": "stopping",
                    "message": "Service stop command issued",
                }
            else:
                return {
                    "status": "error",
                    "message": result.stderr or result.stdout,
                }

        except subprocess.TimeoutExpired:
            return {
                "status": "error",
                "message": "Service stop timed out",
            }
        except Exception as e:
            return {
                "status": "error",
                "message": str(e),
            }

    async def close(self) -> None:
        """Close the HTTP client."""
        if self._client:
            await self._client.aclose()
            self._client = None


# Global client instance
_client: NativeShimClient | None = None


def get_shim_client() -> NativeShimClient:
    """Get the global NativeShim client instance."""
    global _client
    if _client is None:
        _client = NativeShimClient()
    return _client
