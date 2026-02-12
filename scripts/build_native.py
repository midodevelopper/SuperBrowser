#!/usr/bin/env python3
"""
Native Services Build Script

Builds the native components of Super Browser:
- network-shim (Rust) - Network proxy with TLS fingerprinting
- os-helper (Go) - OS-level operations helper

Usage:
    python scripts/build_native.py          # Build all
    python scripts/build_native.py shim     # Build network-shim only
    python scripts/build_native.py helper   # Build os-helper only
    python scripts/build_native.py --check  # Check toolchain availability
    python scripts/build_native.py --clean  # Clean build artifacts
"""

import argparse
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path


# Project root directory
PROJECT_ROOT = Path(__file__).parent.parent
NATIVE_DIR = PROJECT_ROOT / "native"

# Build output directory
BUILD_OUTPUT = PROJECT_ROOT / "build" / "native"

# Native project paths
NETWORK_SHIM_DIR = NATIVE_DIR / "network-shim"
OS_HELPER_DIR = NATIVE_DIR / "os-helper"


class BuildError(Exception):
    """Build error exception."""
    pass


def check_command(cmd: str) -> tuple[bool, str]:
    """
    Check if a command is available.

    Returns:
        Tuple of (available, version_string)
    """
    try:
        result = subprocess.run(
            [cmd, "--version"],
            capture_output=True,
            text=True,
            timeout=10,
        )
        if result.returncode == 0:
            version = result.stdout.strip().split("\n")[0]
            return True, version
        return False, ""
    except Exception:
        return False, ""


def check_rust_toolchain() -> tuple[bool, str]:
    """Check if Rust toolchain is available."""
    available, version = check_command("rustc")
    if available:
        # Also check cargo
        cargo_available, _ = check_command("cargo")
        if cargo_available:
            return True, version
    return False, "Rust not installed. Install from https://rustup.rs"


def check_go_toolchain() -> tuple[bool, str]:
    """Check if Go toolchain is available."""
    available, version = check_command("go")
    if available:
        return True, version
    return False, "Go not installed. Install from https://go.dev/dl/"


def print_status(message: str, status: str = "INFO"):
    """Print a status message."""
    colors = {
        "INFO": "\033[94m",  # Blue
        "OK": "\033[92m",    # Green
        "WARN": "\033[93m",  # Yellow
        "ERROR": "\033[91m", # Red
        "RESET": "\033[0m",
    }
    print(f"{colors.get(status, '')}{status}: {message}{colors['RESET']}")


def check_toolchains() -> dict[str, tuple[bool, str]]:
    """
    Check availability of all required toolchains.

    Returns:
        Dict of component -> (available, message)
    """
    results = {}

    print("Checking build toolchains...")
    print("-" * 40)

    # Check Rust
    rust_ok, rust_msg = check_rust_toolchain()
    results["rust"] = (rust_ok, rust_msg)
    if rust_ok:
        print_status(f"Rust: {rust_msg}", "OK")
    else:
        print_status(f"Rust: {rust_msg}", "ERROR")

    # Check Go
    go_ok, go_msg = check_go_toolchain()
    results["go"] = (go_ok, go_msg)
    if go_ok:
        print_status(f"Go: {go_msg}", "OK")
    else:
        print_status(f"Go: {go_msg}", "ERROR")

    print("-" * 40)
    return results


def build_network_shim(release: bool = True) -> Path:
    """
    Build the network-shim Rust project.

    Args:
        release: Build in release mode

    Returns:
        Path to built executable
    """
    print_status("Building network-shim (Rust)...")

    if not NETWORK_SHIM_DIR.exists():
        raise BuildError(f"network-shim directory not found: {NETWORK_SHIM_DIR}")

    # Check Rust toolchain
    rust_ok, _ = check_rust_toolchain()
    if not rust_ok:
        raise BuildError("Rust toolchain not available")

    # Build command
    cmd = ["cargo", "build"]
    if release:
        cmd.append("--release")

    print_status(f"Running: {' '.join(cmd)}")

    result = subprocess.run(
        cmd,
        cwd=NETWORK_SHIM_DIR,
        capture_output=True,
        text=True,
    )

    if result.returncode != 0:
        print_status(f"Build failed:\n{result.stderr}", "ERROR")
        raise BuildError(f"network-shim build failed: {result.stderr}")

    # Determine output path
    build_type = "release" if release else "debug"
    exe_name = "network-shim.exe" if platform.system() == "Windows" else "network-shim"
    output_path = NETWORK_SHIM_DIR / "target" / build_type / exe_name

    if not output_path.exists():
        raise BuildError(f"Build output not found: {output_path}")

    # Copy to build output directory
    BUILD_OUTPUT.mkdir(parents=True, exist_ok=True)
    dest_path = BUILD_OUTPUT / exe_name
    shutil.copy2(output_path, dest_path)

    print_status(f"Built: {dest_path}", "OK")
    return dest_path


def build_os_helper(release: bool = True) -> Path:
    """
    Build the os-helper Go project.

    Args:
        release: Build with optimizations

    Returns:
        Path to built executable
    """
    print_status("Building os-helper (Go)...")

    if not OS_HELPER_DIR.exists():
        raise BuildError(f"os-helper directory not found: {OS_HELPER_DIR}")

    # Check Go toolchain
    go_ok, _ = check_go_toolchain()
    if not go_ok:
        raise BuildError("Go toolchain not available")

    # Output path
    exe_name = "os-helper.exe" if platform.system() == "Windows" else "os-helper"
    BUILD_OUTPUT.mkdir(parents=True, exist_ok=True)
    output_path = BUILD_OUTPUT / exe_name

    # Build command
    cmd = [
        "go", "build",
        "-o", str(output_path),
    ]

    if release:
        # Add release optimizations
        cmd.extend(["-ldflags", "-s -w"])

    cmd.append("./src")

    print_status(f"Running: {' '.join(cmd)}")

    result = subprocess.run(
        cmd,
        cwd=OS_HELPER_DIR,
        capture_output=True,
        text=True,
    )

    if result.returncode != 0:
        print_status(f"Build failed:\n{result.stderr}", "ERROR")
        raise BuildError(f"os-helper build failed: {result.stderr}")

    if not output_path.exists():
        raise BuildError(f"Build output not found: {output_path}")

    print_status(f"Built: {output_path}", "OK")
    return output_path


def clean_build():
    """Clean all build artifacts."""
    print_status("Cleaning build artifacts...")

    # Clean Rust target
    rust_target = NETWORK_SHIM_DIR / "target"
    if rust_target.exists():
        print_status(f"Removing {rust_target}")
        shutil.rmtree(rust_target)

    # Clean build output
    if BUILD_OUTPUT.exists():
        print_status(f"Removing {BUILD_OUTPUT}")
        shutil.rmtree(BUILD_OUTPUT)

    print_status("Clean complete", "OK")


def test_network_shim():
    """Test if network-shim can start and respond to health check."""
    exe_name = "network-shim.exe" if platform.system() == "Windows" else "network-shim"
    exe_path = BUILD_OUTPUT / exe_name

    if not exe_path.exists():
        print_status("network-shim not built, skipping test", "WARN")
        return False

    print_status("Testing network-shim...")

    # Start the process
    proc = subprocess.Popen(
        [str(exe_path)],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )

    try:
        import time
        import urllib.request

        # Wait for startup
        time.sleep(2)

        # Try health check
        try:
            response = urllib.request.urlopen("http://127.0.0.1:10000/health", timeout=5)
            if response.status == 200:
                print_status("network-shim health check passed", "OK")
                return True
        except Exception as e:
            print_status(f"Health check failed: {e}", "WARN")
            return False
    finally:
        proc.terminate()
        proc.wait(timeout=5)


def test_os_helper():
    """Test if os-helper can run status command."""
    exe_name = "os-helper.exe" if platform.system() == "Windows" else "os-helper"
    exe_path = BUILD_OUTPUT / exe_name

    if not exe_path.exists():
        print_status("os-helper not built, skipping test", "WARN")
        return False

    print_status("Testing os-helper...")

    result = subprocess.run(
        [str(exe_path), "status"],
        capture_output=True,
        text=True,
        timeout=10,
    )

    if result.returncode == 0:
        print_status("os-helper status check passed", "OK")
        return True
    else:
        print_status(f"Status check failed: {result.stderr}", "WARN")
        return False


def main():
    parser = argparse.ArgumentParser(description="Build Super Browser native services")
    parser.add_argument(
        "component",
        nargs="?",
        choices=["shim", "helper", "all"],
        default="all",
        help="Component to build (default: all)",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Only check toolchain availability",
    )
    parser.add_argument(
        "--clean",
        action="store_true",
        help="Clean build artifacts",
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Build in debug mode",
    )
    parser.add_argument(
        "--test",
        action="store_true",
        help="Run basic tests after build",
    )

    args = parser.parse_args()

    # Clean mode
    if args.clean:
        clean_build()
        return 0

    # Check toolchains
    toolchains = check_toolchains()

    if args.check:
        # Only checking toolchains
        all_ok = all(ok for ok, _ in toolchains.values())
        return 0 if all_ok else 1

    release = not args.debug
    built = []
    errors = []

    # Build network-shim
    if args.component in ["shim", "all"]:
        if toolchains["rust"][0]:
            try:
                path = build_network_shim(release=release)
                built.append(("network-shim", path))
            except BuildError as e:
                errors.append(("network-shim", str(e)))
        else:
            print_status("Skipping network-shim (Rust not available)", "WARN")

    # Build os-helper
    if args.component in ["helper", "all"]:
        if toolchains["go"][0]:
            try:
                path = build_os_helper(release=release)
                built.append(("os-helper", path))
            except BuildError as e:
                errors.append(("os-helper", str(e)))
        else:
            print_status("Skipping os-helper (Go not available)", "WARN")

    # Summary
    print()
    print("=" * 40)
    print("BUILD SUMMARY")
    print("=" * 40)

    if built:
        print_status(f"Successfully built: {len(built)} component(s)", "OK")
        for name, path in built:
            print(f"  - {name}: {path}")

    if errors:
        print_status(f"Failed: {len(errors)} component(s)", "ERROR")
        for name, error in errors:
            print(f"  - {name}: {error}")

    # Run tests if requested
    if args.test and built:
        print()
        print("=" * 40)
        print("RUNNING TESTS")
        print("=" * 40)

        for name, _ in built:
            if name == "network-shim":
                test_network_shim()
            elif name == "os-helper":
                test_os_helper()

    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
