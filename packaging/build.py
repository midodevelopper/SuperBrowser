#!/usr/bin/env python3
"""
Super Browser Build Script

Builds all components of Super Browser:
1. Python engine (PyInstaller)
2. NativeShim Rust service
3. OSHelper Go wrapper
4. Copies all artifacts to dist/

Usage:
    python packaging/build.py [--release] [--skip-python] [--skip-rust] [--skip-go]
"""

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path


def run_command(cmd: list[str], cwd: Path | None = None, check: bool = True) -> subprocess.CompletedProcess:
    """Run a command and print output."""
    print(f"Running: {' '.join(cmd)}")
    result = subprocess.run(
        cmd,
        cwd=cwd,
        capture_output=False,
        text=True,
    )
    if check and result.returncode != 0:
        print(f"Command failed with exit code {result.returncode}")
        sys.exit(1)
    return result


def build_python(project_root: Path, dist_dir: Path) -> None:
    """Build Python application with PyInstaller."""
    print("\n=== Building Python Engine ===\n")

    spec_file = project_root / "packaging" / "superbrowser.spec"

    run_command([
        sys.executable, "-m", "PyInstaller",
        "--clean",
        "--noconfirm",
        "--distpath", str(dist_dir),
        "--workpath", str(project_root / "build"),
        str(spec_file),
    ], cwd=project_root)

    print("Python build complete!")


def build_rust(project_root: Path, dist_dir: Path, release: bool) -> None:
    """Build Rust NativeShim service."""
    print("\n=== Building NativeShim (Rust) ===\n")

    rust_dir = project_root / "native" / "network-shim"

    if not rust_dir.exists():
        print(f"Rust project not found at {rust_dir}")
        return

    cmd = ["cargo", "build"]
    if release:
        cmd.append("--release")

    run_command(cmd, cwd=rust_dir)

    # Copy artifact
    target_dir = "release" if release else "debug"
    exe_name = "network-shim.exe" if sys.platform == "win32" else "network-shim"
    src_path = rust_dir / "target" / target_dir / exe_name

    if src_path.exists():
        native_dir = dist_dir / "native"
        native_dir.mkdir(parents=True, exist_ok=True)
        dest_path = native_dir / "native-shim.exe"
        shutil.copy2(src_path, dest_path)
        print(f"Copied {src_path} -> {dest_path}")
    else:
        print(f"Warning: Rust artifact not found at {src_path}")

    print("Rust build complete!")


def build_go(project_root: Path, dist_dir: Path, release: bool) -> None:
    """Build Go OSHelper wrapper."""
    print("\n=== Building OSHelper (Go) ===\n")

    go_dir = project_root / "native" / "os-helper"

    if not go_dir.exists():
        print(f"Go project not found at {go_dir}")
        return

    # Set up Go environment
    env = os.environ.copy()
    if release:
        env["CGO_ENABLED"] = "0"

    output_name = "os-helper.exe" if sys.platform == "win32" else "os-helper"
    output_path = dist_dir / "native" / output_name

    (dist_dir / "native").mkdir(parents=True, exist_ok=True)

    cmd = [
        "go", "build",
        "-o", str(output_path),
    ]

    if release:
        cmd.extend(["-ldflags", "-s -w"])

    cmd.append("./src")

    run_command(cmd, cwd=go_dir)

    print("Go build complete!")


def copy_scripts(project_root: Path, dist_dir: Path) -> None:
    """Copy PowerShell scripts."""
    print("\n=== Copying Scripts ===\n")

    scripts_src = project_root / "native" / "os-helper" / "scripts"
    scripts_dst = dist_dir / "scripts"

    if scripts_src.exists():
        if scripts_dst.exists():
            shutil.rmtree(scripts_dst)
        shutil.copytree(scripts_src, scripts_dst)
        print(f"Copied scripts to {scripts_dst}")
    else:
        print(f"Warning: Scripts directory not found at {scripts_src}")


def copy_static_files(project_root: Path, dist_dir: Path) -> None:
    """Copy static files."""
    print("\n=== Copying Static Files ===\n")

    static_src = project_root / "src" / "static"
    static_dst = dist_dir / "static"

    if static_src.exists():
        if static_dst.exists():
            shutil.rmtree(static_dst)
        shutil.copytree(static_src, static_dst)
        print(f"Copied static files to {static_dst}")


def create_version_file(dist_dir: Path, version: str) -> None:
    """Create version file."""
    version_file = dist_dir / "VERSION"
    version_file.write_text(version)
    print(f"Created {version_file} with version {version}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Build Super Browser")
    parser.add_argument("--release", action="store_true", help="Build in release mode")
    parser.add_argument("--skip-python", action="store_true", help="Skip Python build")
    parser.add_argument("--skip-rust", action="store_true", help="Skip Rust build")
    parser.add_argument("--skip-go", action="store_true", help="Skip Go build")
    parser.add_argument("--version", default="0.1.0", help="Version string")
    args = parser.parse_args()

    # Determine paths
    script_dir = Path(__file__).parent
    project_root = script_dir.parent
    dist_dir = project_root / "dist"

    print(f"Project root: {project_root}")
    print(f"Distribution directory: {dist_dir}")
    print(f"Release mode: {args.release}")
    print(f"Version: {args.version}")

    # Clean dist directory
    if dist_dir.exists():
        print(f"\nCleaning {dist_dir}...")
        shutil.rmtree(dist_dir)
    dist_dir.mkdir(parents=True)

    # Build components
    if not args.skip_python:
        build_python(project_root, dist_dir)

    if not args.skip_rust:
        build_rust(project_root, dist_dir, args.release)

    if not args.skip_go:
        build_go(project_root, dist_dir, args.release)

    # Copy additional files
    copy_scripts(project_root, dist_dir)
    copy_static_files(project_root, dist_dir)
    create_version_file(dist_dir, args.version)

    print("\n=== Build Complete ===")
    print(f"\nArtifacts are in: {dist_dir}")

    # List contents
    print("\nContents:")
    for item in sorted(dist_dir.rglob("*")):
        if item.is_file():
            rel_path = item.relative_to(dist_dir)
            size = item.stat().st_size
            print(f"  {rel_path} ({size:,} bytes)")


if __name__ == "__main__":
    main()
