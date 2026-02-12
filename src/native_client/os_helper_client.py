"""
OSHelper Client

Client for invoking OSHelper operations.
Handles MAC address changes, device name spoofing, and firewall rules.

Implementation: M4 milestone
"""

import asyncio
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import structlog

logger = structlog.get_logger(__name__)

# Default configuration
OS_HELPER_EXE = "os-helper.exe"
DEFAULT_TIMEOUT = 60


class OSHelperError(Exception):
    """Base exception for OSHelper errors."""

    pass


class OSHelperNotAvailable(OSHelperError):
    """OSHelper is not available on this platform."""

    pass


class OSHelperElevationRequired(OSHelperError):
    """Operation requires elevation."""

    pass


def get_os_helper_path() -> Path | None:
    """
    Get the path to the OSHelper executable.

    Returns:
        Path to os-helper.exe or None if not found
    """
    if sys.platform != "win32":
        return None

    # Check common locations
    search_paths = [
        # Development path
        Path(__file__).parent.parent.parent / "native" / "os-helper" / "os-helper.exe",
        # Installed path
        Path(os.environ.get("ProgramFiles", "C:\\Program Files")) / "SuperBrowser" / "native" / "os-helper.exe",
        # Current directory
        Path.cwd() / "os-helper.exe",
    ]

    for path in search_paths:
        if path.exists():
            return path

    # Check PATH
    import shutil
    exe_path = shutil.which("os-helper.exe")
    if exe_path:
        return Path(exe_path)

    return None


class OSHelperClient:
    """
    Client for OSHelper operations.

    Coordinates with OSHelper to:
    - Change MAC addresses (temporary)
    - Spoof device names (temporary)
    - Manage firewall rules (opt-in only)
    - Track and rollback changes
    """

    def __init__(
        self,
        exe_path: Path | None = None,
        timeout: int = DEFAULT_TIMEOUT,
    ) -> None:
        """
        Initialize the OSHelper client.

        Args:
            exe_path: Path to os-helper.exe
            timeout: Command timeout in seconds
        """
        self.exe_path = exe_path or get_os_helper_path()
        self.timeout = timeout
        self._available: bool | None = None
        self._pending_actions: dict[str, Any] = {}

    async def _run_command(
        self,
        command: str,
        args: list[str],
    ) -> dict[str, Any]:
        """
        Run an OSHelper command.

        Args:
            command: Command name
            args: Command arguments

        Returns:
            dict: Command result

        Raises:
            OSHelperNotAvailable: If OSHelper is not available
            OSHelperError: For other errors
        """
        if sys.platform != "win32":
            raise OSHelperNotAvailable("OSHelper is only available on Windows")

        if not self.exe_path or not self.exe_path.exists():
            raise OSHelperNotAvailable("OSHelper executable not found")

        cmd = [str(self.exe_path), command] + args

        logger.debug("oshelper_command", cmd=cmd)

        try:
            # Run the command
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )

            stdout, stderr = await asyncio.wait_for(
                process.communicate(),
                timeout=self.timeout,
            )

            output = stdout.decode("utf-8", errors="replace")

            logger.debug("oshelper_output", output=output, returncode=process.returncode)

            # Parse JSON output
            try:
                result = json.loads(output)
            except json.JSONDecodeError:
                result = {
                    "success": process.returncode == 0,
                    "output": output,
                    "error": stderr.decode("utf-8", errors="replace") if stderr else None,
                }

            if not result.get("success", False):
                error_msg = result.get("error", "Unknown error")
                if "Administrator privileges required" in error_msg:
                    raise OSHelperElevationRequired(error_msg)
                raise OSHelperError(error_msg)

            return result

        except asyncio.TimeoutError:
            logger.error("oshelper_timeout", command=command)
            raise OSHelperError(f"Command timed out: {command}")

        except OSHelperError:
            raise

        except Exception as e:
            logger.error("oshelper_error", command=command, error=str(e))
            raise OSHelperError(f"Command failed: {e}") from e

    async def check_availability(self) -> bool:
        """
        Check if OSHelper is available.

        Returns:
            bool: True if OSHelper can be invoked
        """
        try:
            result = await self._run_command("status", [])
            self._available = result.get("output", {}).get("available", False)
            logger.debug("oshelper_availability_check", available=self._available)
            return self._available
        except Exception as e:
            logger.debug("oshelper_not_available", error=str(e))
            self._available = False
            return False

    async def get_network_adapters(self) -> list[dict[str, Any]]:
        """
        Get list of network adapters.

        Returns:
            list: Network adapter information including MAC addresses
        """
        logger.debug("oshelper_get_network_adapters")

        result = await self._run_command("adapters", [])
        output = result.get("output", {})

        if isinstance(output, dict):
            return output.get("adapters", [])
        return []

    async def apply_mac_change(
        self,
        profile_id: str,
        adapter_name: str,
        new_mac: str,
    ) -> dict[str, Any]:
        """
        Apply a MAC address change.

        Args:
            profile_id: Associated profile ID
            adapter_name: Network adapter name
            new_mac: New MAC address to set

        Returns:
            dict: Action result with original_mac for rollback
        """
        logger.info(
            "oshelper_mac_change_requested",
            profile_id=profile_id,
            adapter_name=adapter_name,
        )

        result = await self._run_command(
            "mac-change",
            ["--adapter", adapter_name, "--mac", new_mac],
        )

        output = result.get("output", {})
        original_mac = output.get("original_mac", "")

        # Store for rollback tracking
        self._pending_actions[profile_id] = {
            "type": "mac_change",
            "adapter_name": adapter_name,
            "original_mac": original_mac,
        }

        logger.info(
            "oshelper_mac_change_applied",
            profile_id=profile_id,
            original_mac=original_mac,
        )

        return {
            "success": True,
            "original_mac": original_mac,
            "new_mac": new_mac,
            "adapter_name": adapter_name,
        }

    async def apply_device_name_change(
        self,
        profile_id: str,
        new_name: str,
    ) -> dict[str, Any]:
        """
        Apply a device name change.

        Args:
            profile_id: Associated profile ID
            new_name: New device name to set

        Returns:
            dict: Action result with original_name for rollback
        """
        logger.info(
            "oshelper_device_name_change_requested",
            profile_id=profile_id,
        )

        result = await self._run_command(
            "device-name",
            ["--name", new_name],
        )

        output = result.get("output", {})
        original_name = output.get("original_name", "")

        # Store for rollback tracking
        self._pending_actions[profile_id] = {
            "type": "device_name",
            "original_name": original_name,
        }

        logger.info(
            "oshelper_device_name_change_applied",
            profile_id=profile_id,
            original_name=original_name,
            restart_required=output.get("restart_required", False),
        )

        return {
            "success": True,
            "original_name": original_name,
            "new_name": new_name,
            "restart_required": output.get("restart_required", False),
        }

    async def apply_firewall_rules(
        self,
        profile_id: str,
        port_range: tuple[int, int],
    ) -> dict[str, Any]:
        """
        Apply firewall rules for NativeShim ports.

        Args:
            profile_id: Associated profile ID
            port_range: Tuple of (start_port, end_port)

        Returns:
            dict: Action result with rule_names for rollback
        """
        port_start, port_end = port_range

        logger.info(
            "oshelper_firewall_rules_requested",
            profile_id=profile_id,
            port_range=f"{port_start}-{port_end}",
        )

        result = await self._run_command(
            "firewall-add",
            [
                "--profile-id", profile_id,
                "--port-start", str(port_start),
                "--port-end", str(port_end),
            ],
        )

        output = result.get("output", {})
        rule_names = output.get("rule_names", [])

        # Store for rollback tracking
        self._pending_actions[profile_id] = {
            "type": "firewall_rule",
            "rule_names": rule_names,
        }

        logger.info(
            "oshelper_firewall_rules_applied",
            profile_id=profile_id,
            rules=rule_names,
        )

        return {
            "success": True,
            "rule_names": rule_names,
            "port_range": port_range,
        }

    async def rollback_action(self, action_id: str) -> dict[str, Any]:
        """
        Rollback a specific OSHelper action.

        Args:
            action_id: ID of the action to rollback

        Returns:
            dict: Rollback result
        """
        logger.info("oshelper_rollback_requested", action_id=action_id)

        # Get action details from database (this should be passed in)
        # For now, use the in-memory tracking
        action_info = self._pending_actions.get(action_id)

        if not action_info:
            logger.warning("oshelper_action_not_found", action_id=action_id)
            return {"success": False, "error": "Action not found"}

        action_type = action_info.get("type")

        args = [
            "--action-id", action_id,
            "--type", action_type,
        ]

        if action_type == "mac_change":
            args.extend([
                "--original", action_info.get("original_mac", ""),
                "--adapter", action_info.get("adapter_name", ""),
            ])
        elif action_type == "device_name":
            args.extend([
                "--original", action_info.get("original_name", ""),
            ])
        elif action_type == "firewall_rule":
            rule_names = action_info.get("rule_names", [])
            args.extend([
                "--original", ",".join(rule_names),
            ])

        result = await self._run_command("rollback", args)

        # Remove from pending actions
        self._pending_actions.pop(action_id, None)

        logger.info("oshelper_rollback_complete", action_id=action_id)

        return result

    async def rollback_profile_actions(self, profile_id: str) -> list[dict[str, Any]]:
        """
        Rollback all OSHelper actions for a profile.

        Called automatically when a profile stops.

        Args:
            profile_id: Profile ID to rollback

        Returns:
            list: Results of all rollback operations
        """
        logger.info("oshelper_profile_rollback_requested", profile_id=profile_id)

        results = []

        # Get action from in-memory tracking
        action_info = self._pending_actions.get(profile_id)

        if action_info:
            try:
                result = await self.rollback_action(profile_id)
                results.append(result)
            except Exception as e:
                logger.error(
                    "oshelper_rollback_failed",
                    profile_id=profile_id,
                    error=str(e),
                )
                results.append({"success": False, "error": str(e)})

        return results

    async def get_status(self) -> dict[str, Any]:
        """
        Get OSHelper status.

        Returns:
            dict: Status information
        """
        try:
            result = await self._run_command("status", [])
            output = result.get("output", {})
            return {
                "available": output.get("available", False),
                "requires_elevation": output.get("requires_elevation", True),
                "platform": output.get("platform", sys.platform),
                "scripts_path": output.get("scripts_path"),
            }
        except OSHelperNotAvailable:
            return {
                "available": False,
                "requires_elevation": True,
                "message": "OSHelper not available on this platform",
            }
        except Exception as e:
            return {
                "available": False,
                "requires_elevation": True,
                "message": str(e),
            }


# Global client instance
_client: OSHelperClient | None = None


def get_os_helper_client() -> OSHelperClient:
    """Get the global OSHelper client instance."""
    global _client
    if _client is None:
        _client = OSHelperClient()
    return _client
