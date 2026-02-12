"""
Super Browser CLI

Command-line interface for controlling the Super Browser engine.
Provides commands for profile management, service control, and diagnostics.

Usage:
    sb --help
    sb profile list
    sb profile start <profile_id>
    sb service status
    sb --install-playwright
"""

import asyncio
import subprocess
import sys
from functools import wraps
from pathlib import Path
from typing import Any, Callable

import click
import httpx

# API base URL (local engine)
API_BASE_URL = "http://127.0.0.1:8765/api/v1"

# Version
VERSION = "0.1.0"


def async_command(f: Callable) -> Callable:
    """Decorator to run async functions in click commands."""

    @wraps(f)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        return asyncio.run(f(*args, **kwargs))

    return wrapper


def get_api_client() -> httpx.Client:
    """
    Get an HTTP client configured for the local API.

    Returns:
        httpx.Client: Configured HTTP client
    """
    import os

    # Use dev token from env or default
    token = os.environ.get("SB_DEV_TOKEN", "local-token-placeholder")

    return httpx.Client(
        base_url=API_BASE_URL,
        timeout=30.0,
        headers={
            "X-Local-Token": token,
        },
    )


def handle_api_error(response: httpx.Response) -> None:
    """
    Handle API error responses.

    Args:
        response: HTTP response object
    """
    if response.status_code >= 400:
        try:
            error = response.json().get("error", {})
            click.echo(f"Error: {error.get('message', 'Unknown error')}", err=True)
            if error.get("code"):
                click.echo(f"Code: {error['code']}", err=True)
        except Exception:
            click.echo(f"Error: HTTP {response.status_code}", err=True)
        sys.exit(1)


# ============================================================================
# Main CLI Group
# ============================================================================


@click.group(invoke_without_command=True)
@click.option("--version", "-v", is_flag=True, help="Show version and exit")
@click.option(
    "--install-playwright",
    is_flag=True,
    help="Install Playwright browsers",
)
@click.pass_context
def cli(ctx: click.Context, version: bool, install_playwright: bool) -> None:
    """
    Super Browser CLI - Control the Super Browser engine.

    Run 'sb COMMAND --help' for more information on a command.
    """
    if version:
        click.echo(f"Super Browser CLI v{VERSION}")
        return

    if install_playwright:
        install_playwright_browsers()
        return

    if ctx.invoked_subcommand is None:
        click.echo(ctx.get_help())


# ============================================================================
# Playwright Installation
# ============================================================================


def install_playwright_browsers() -> None:
    """Install Playwright browser binaries."""
    click.echo("Installing Playwright browsers...")

    try:
        # Run playwright install
        result = subprocess.run(
            [sys.executable, "-m", "playwright", "install"],
            capture_output=True,
            text=True,
        )

        if result.returncode == 0:
            click.echo("Playwright browsers installed successfully.")
            if result.stdout:
                click.echo(result.stdout)
        else:
            click.echo("Failed to install Playwright browsers.", err=True)
            if result.stderr:
                click.echo(result.stderr, err=True)
            sys.exit(1)

    except FileNotFoundError:
        click.echo(
            "Error: Playwright not found. Install it with: pip install playwright",
            err=True,
        )
        sys.exit(1)


# ============================================================================
# Profile Commands
# ============================================================================


@cli.group()
def profile() -> None:
    """Profile management commands."""
    pass


@profile.command("list")
@click.option("--group", "-g", help="Filter by group name")
@click.option("--tag", "-t", help="Filter by tag")
@click.option("--status", "-s", help="Filter by status (running/stopped)")
@click.option("--limit", "-l", default=100, help="Maximum number of profiles")
def profile_list(
    group: str | None,
    tag: str | None,
    status: str | None,
    limit: int,
) -> None:
    """List all profiles."""
    with get_api_client() as client:
        params = {"limit": limit}
        if group:
            params["group"] = group
        if tag:
            params["tag"] = tag
        if status:
            params["status"] = status

        response = client.get("/profiles", params=params)
        handle_api_error(response)

        data = response.json()
        profiles = data.get("items", [])

        if not profiles:
            click.echo("No profiles found.")
            return

        # Table header
        click.echo(f"{'ID':<40} {'Name':<25} {'Group':<15} {'Status':<10}")
        click.echo("-" * 90)

        for p in profiles:
            group_name = p.get('group_name') or '-'
            status = p.get('status') or 'stopped'
            click.echo(
                f"{p['id']:<40} {p['name']:<25} {group_name:<15} "
                f"{status:<10}"
            )

        click.echo(f"\nTotal: {data.get('total', len(profiles))} profiles")


@profile.command("create")
@click.argument("name")
@click.option("--group", "-g", help="Group name")
@click.option("--tag", "-t", multiple=True, help="Tags (can be specified multiple times)")
def profile_create(name: str, group: str | None, tag: tuple[str, ...]) -> None:
    """Create a new profile."""
    with get_api_client() as client:
        payload = {
            "name": name,
            "config": {},
        }
        if group:
            payload["group_name"] = group
        if tag:
            payload["tags"] = list(tag)

        response = client.post("/profiles", json=payload)
        handle_api_error(response)

        profile = response.json()
        click.echo(f"Profile created: {profile['id']}")
        click.echo(f"Name: {profile['name']}")


@profile.command("start")
@click.argument("profile_id")
@click.option("--headless", is_flag=True, help="Run in headless mode")
@click.option("--url", "-u", multiple=True, help="URLs to open")
def profile_start(profile_id: str, headless: bool, url: tuple[str, ...]) -> None:
    """Start a profile session."""
    with get_api_client() as client:
        payload = {"headless": headless}
        if url:
            payload["openUrls"] = list(url)

        response = client.post(f"/profiles/{profile_id}/start", json=payload)
        handle_api_error(response)

        result = response.json()
        click.echo(f"Profile starting: {profile_id}")
        click.echo(f"Run ID: {result.get('run_id', 'N/A')}")
        click.echo(f"Status: {result.get('status', 'STARTING')}")


@profile.command("stop")
@click.argument("profile_id")
def profile_stop(profile_id: str) -> None:
    """Stop a profile session."""
    with get_api_client() as client:
        response = client.post(f"/profiles/{profile_id}/stop")
        handle_api_error(response)

        click.echo(f"Profile stopped: {profile_id}")


@profile.command("status")
@click.argument("profile_id")
def profile_status(profile_id: str) -> None:
    """Get profile run status."""
    with get_api_client() as client:
        response = client.get(f"/profiles/{profile_id}/status")
        handle_api_error(response)

        status = response.json()
        click.echo(f"Profile: {profile_id}")
        click.echo(f"Status: {status.get('status', 'unknown')}")
        if status.get("run_id"):
            click.echo(f"Run ID: {status['run_id']}")
        if status.get("pid"):
            click.echo(f"PID: {status['pid']}")
        if status.get("start_ts"):
            click.echo(f"Started: {status['start_ts']}")
        if status.get("end_ts"):
            click.echo(f"Ended: {status['end_ts']}")
        if status.get("error_message"):
            click.echo(f"Error: {status['error_message']}")


@profile.command("clone")
@click.argument("profile_id")
@click.option("--name", "-n", help="Name for the cloned profile")
@click.option("--copy-data", is_flag=True, help="Copy browser data directory")
def profile_clone(profile_id: str, name: str | None, copy_data: bool) -> None:
    """Clone an existing profile."""
    with get_api_client() as client:
        payload = {"copy_user_data_dir": copy_data}
        if name:
            payload["new_name"] = name

        response = client.post(f"/profiles/{profile_id}/clone", json=payload)
        handle_api_error(response)

        cloned = response.json()
        click.echo(f"Profile cloned successfully!")
        click.echo(f"New ID: {cloned['id']}")
        click.echo(f"Name: {cloned['name']}")


@profile.command("delete")
@click.argument("profile_id")
@click.option("--force", is_flag=True, help="Skip confirmation")
def profile_delete(profile_id: str, force: bool) -> None:
    """Delete a profile."""
    if not force:
        click.confirm(f"Are you sure you want to delete profile {profile_id}?", abort=True)

    with get_api_client() as client:
        response = client.delete(f"/profiles/{profile_id}")
        if response.status_code == 204:
            click.echo(f"Profile deleted: {profile_id}")
        else:
            handle_api_error(response)


@profile.command("show")
@click.argument("profile_id")
def profile_show(profile_id: str) -> None:
    """Show detailed profile information."""
    with get_api_client() as client:
        response = client.get(f"/profiles/{profile_id}")
        handle_api_error(response)

        p = response.json()
        click.echo(f"Profile Details")
        click.echo("=" * 40)
        click.echo(f"ID: {p['id']}")
        click.echo(f"Name: {p['name']}")
        click.echo(f"Group: {p.get('group_name', '-')}")
        click.echo(f"Tags: {', '.join(p.get('tags', [])) or '-'}")
        click.echo(f"Engine: {p.get('engine_type', 'playwright')}")
        click.echo(f"User Data Dir: {p.get('user_data_dir', '-')}")
        click.echo(f"Created: {p.get('created_at', '-')}")
        click.echo(f"Updated: {p.get('updated_at', '-')}")


@profile.command("edit")
@click.argument("profile_id")
@click.option("--name", "-n", help="New profile name")
@click.option("--group", "-g", help="New group name (use empty string to clear)")
@click.option("--tag", "-t", multiple=True, help="Replace all tags (can be specified multiple times)")
@click.option("--add-tag", multiple=True, help="Add tag(s) to existing tags")
@click.option("--remove-tag", multiple=True, help="Remove tag(s) from existing tags")
def profile_edit(
    profile_id: str,
    name: str | None,
    group: str | None,
    tag: tuple[str, ...],
    add_tag: tuple[str, ...],
    remove_tag: tuple[str, ...],
) -> None:
    """
    Edit an existing profile.

    Examples:
        sb profile edit <id> --name "New Name"
        sb profile edit <id> --group "My Group"
        sb profile edit <id> --tag tag1 --tag tag2  # Replace all tags
        sb profile edit <id> --add-tag newtag       # Add a tag
        sb profile edit <id> --remove-tag oldtag   # Remove a tag
    """
    with get_api_client() as client:
        # First, get current profile
        response = client.get(f"/profiles/{profile_id}")

        if response.status_code == 404:
            click.echo(f"Error: Profile {profile_id} not found", err=True)
            sys.exit(1)

        handle_api_error(response)
        current = response.json()

        # Build update payload
        update_data: dict[str, Any] = {}

        if name is not None:
            update_data["name"] = name

        if group is not None:
            # Allow empty string to clear group
            update_data["group_name"] = group if group else None

        # Handle tags
        if tag:
            # Replace all tags with the provided ones
            update_data["tags"] = list(tag)
        elif add_tag or remove_tag:
            # Modify existing tags
            current_tags = set(current.get("tags") or [])

            for t in add_tag:
                current_tags.add(t)

            for t in remove_tag:
                current_tags.discard(t)

            update_data["tags"] = list(current_tags)

        if not update_data:
            click.echo("No changes specified. Use --help for options.")
            return

        # Send update
        response = client.put(
            f"/profiles/{profile_id}",
            json=update_data,
        )
        handle_api_error(response)
        updated = response.json()

        click.echo(f"Profile updated: {updated['name']}")
        if "group_name" in update_data:
            click.echo(f"  Group: {updated.get('group_name') or '(none)'}")
        if "tags" in update_data:
            tags_str = ", ".join(updated.get("tags") or []) or "(none)"
            click.echo(f"  Tags: {tags_str}")


# ============================================================================
# Service Commands
# ============================================================================


@cli.group()
def service() -> None:
    """Service management commands."""
    pass


@service.command("status")
def service_status() -> None:
    """Check engine service status."""
    try:
        with get_api_client() as client:
            response = client.get("/health")

            if response.status_code == 200:
                health = response.json()
                click.echo("Engine Status: RUNNING")
                click.echo(f"Version: {health.get('version', 'unknown')}")
                click.echo(f"Database: {health.get('database', 'unknown')}")
                click.echo(f"NativeShim: {health.get('native_shim', 'unknown')}")
                click.echo(f"OSHelper: {health.get('os_helper', 'unknown')}")
            else:
                click.echo("Engine Status: ERROR")
                click.echo(f"HTTP {response.status_code}")
    except httpx.ConnectError:
        click.echo("Engine Status: NOT RUNNING")
        click.echo("The Super Browser engine is not running.")
        click.echo("Start it with: sb service start")
    except Exception as e:
        click.echo(f"Error checking status: {e}", err=True)


@service.command("start")
def service_start() -> None:
    """Start the engine service."""
    # TODO: Implement Windows service control in M4
    click.echo("Starting Super Browser engine...")
    click.echo("Note: Windows service control not implemented in M0.")
    click.echo("For development, run: python -m src.api.main")


@service.command("stop")
def service_stop() -> None:
    """Stop the engine service."""
    # TODO: Implement Windows service control in M4
    click.echo("Stopping Super Browser engine...")
    click.echo("Note: Windows service control not implemented in M0.")


@service.command("restart")
def service_restart() -> None:
    """Restart the engine service."""
    # TODO: Implement Windows service control in M4
    click.echo("Restarting Super Browser engine...")
    click.echo("Note: Windows service control not implemented in M0.")


# ============================================================================
# Recovery Commands
# ============================================================================


@cli.group()
def recovery() -> None:
    """Recovery and diagnostics commands."""
    pass


@recovery.command("unlock")
@click.argument("profile_id")
@click.option("--force", is_flag=True, help="Force unlock without confirmation")
def recovery_unlock(profile_id: str, force: bool) -> None:
    """Manually unlock a profile's user_data_dir."""
    from src.core.lock_manager import LockManager

    # First get the profile to find user_data_dir
    with get_api_client() as client:
        response = client.get(f"/profiles/{profile_id}")
        if response.status_code == 404:
            click.echo(f"Profile not found: {profile_id}", err=True)
            sys.exit(1)
        handle_api_error(response)

        profile = response.json()
        user_data_dir = profile.get("user_data_dir")

    if not user_data_dir:
        click.echo("Profile has no user_data_dir", err=True)
        sys.exit(1)

    # Check lock status
    lock_info = LockManager.get_lock_info(user_data_dir)

    if not lock_info:
        click.echo(f"Profile {profile_id} is not locked.")
        return

    click.echo(f"Lock found:")
    click.echo(f"  Run ID: {lock_info.get('run_id', 'unknown')}")
    click.echo(f"  PID: {lock_info.get('pid', 'unknown')}")
    click.echo(f"  Stale: {lock_info.get('is_stale', False)}")
    click.echo(f"  Process Alive: {lock_info.get('process_alive', False)}")

    if not force:
        click.confirm(
            f"Are you sure you want to force unlock profile {profile_id}?",
            abort=True,
        )

    if LockManager.release_lock(user_data_dir):
        click.echo(f"Profile {profile_id} unlocked successfully.")
    else:
        click.echo(f"Failed to unlock profile {profile_id}.", err=True)
        sys.exit(1)


@recovery.command("stale")
def recovery_stale() -> None:
    """Check for and optionally clean up stale locks."""
    click.echo("Checking for stale locks...")

    # List all profiles and check their locks
    with get_api_client() as client:
        response = client.get("/profiles", params={"limit": 1000})
        handle_api_error(response)

        profiles = response.json().get("items", [])

    from src.core.lock_manager import LockManager

    stale_count = 0
    for p in profiles:
        user_data_dir = p.get("user_data_dir")
        if user_data_dir:
            lock_info = LockManager.get_lock_info(user_data_dir)
            if lock_info and lock_info.get("is_stale"):
                stale_count += 1
                click.echo(f"Stale lock found: {p['name']} ({p['id']})")
                click.echo(f"  Run ID: {lock_info.get('run_id')}")
                click.echo(f"  PID: {lock_info.get('pid')}")

    if stale_count == 0:
        click.echo("No stale locks found.")
    else:
        click.echo(f"\nFound {stale_count} stale locks.")
        if click.confirm("Clean up stale locks?"):
            for p in profiles:
                user_data_dir = p.get("user_data_dir")
                if user_data_dir:
                    if LockManager.recover_stale_lock(user_data_dir):
                        click.echo(f"  Recovered: {p['name']}")
            click.echo("Stale lock cleanup complete.")


@cli.command("status")
@click.option("--recover", is_flag=True, help="Attempt automated recovery")
def status_command(recover: bool) -> None:
    """Show overall system status and optionally recover stale locks."""
    click.echo("Super Browser Status")
    click.echo("=" * 40)

    # Check engine
    try:
        with get_api_client() as client:
            response = client.get("/health")
            if response.status_code == 200:
                click.echo("Engine: RUNNING")
            else:
                click.echo("Engine: ERROR")
    except httpx.ConnectError:
        click.echo("Engine: NOT RUNNING")

    # TODO: Check for stale locks when implemented in M1
    if recover:
        click.echo("\nRecovery mode enabled.")
        click.echo("Note: Automated recovery not implemented in M0.")


# ============================================================================
# Diagnostics Commands
# ============================================================================


@cli.command("diagnostics")
@click.option("--run", "run_id", help="Create diagnostics bundle for a specific run")
def diagnostics(run_id: str | None) -> None:
    """Generate diagnostics bundle."""
    click.echo("Generating diagnostics bundle...")

    if run_id:
        click.echo(f"Run ID: {run_id}")

    # TODO: Implement diagnostics bundle in M2
    click.echo("Note: Diagnostics bundle not implemented in M0.")
    click.echo("Will include: engine.log, profile logs, traces, db snapshot")


# ============================================================================
# Entry Point
# ============================================================================


def main() -> None:
    """Main entry point for the CLI."""
    cli()


if __name__ == "__main__":
    main()
