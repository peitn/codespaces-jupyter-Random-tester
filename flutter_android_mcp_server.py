#!/usr/bin/env python3
"""MCP server exposing Flutter & Android SDK tools."""

import asyncio
import os
import subprocess
import tempfile
from pathlib import Path

from mcp.server.fastmcp import FastMCP

ANDROID_HOME = "/opt/android-sdk"
FLUTTER_BIN = "/opt/flutter/bin/flutter"
ADB_BIN = f"{ANDROID_HOME}/platform-tools/adb"
WORK_DIR = "/tmp/flutter_projects"

os.makedirs(WORK_DIR, exist_ok=True)

ENV = {
    **os.environ,
    "ANDROID_HOME": ANDROID_HOME,
    "ANDROID_SDK_ROOT": ANDROID_HOME,
    "PATH": f"/opt/flutter/bin:{ANDROID_HOME}/platform-tools:{ANDROID_HOME}/cmdline-tools/latest/bin:{os.environ.get('PATH', '')}",
    "HOME": "/root",
}

mcp = FastMCP("flutter-android-dev", host="0.0.0.0", port=8765, streamable_http_path="/mcp")


def _run(cmd: list[str], cwd: str | None = None, timeout: int = 300) -> dict:
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
            cwd=cwd,
            env=ENV,
        )
        return {
            "stdout": result.stdout,
            "stderr": result.stderr,
            "returncode": result.returncode,
            "ok": result.returncode == 0,
        }
    except subprocess.TimeoutExpired:
        return {"stdout": "", "stderr": f"Timeout after {timeout}s", "returncode": -1, "ok": False}
    except Exception as e:
        return {"stdout": "", "stderr": str(e), "returncode": -1, "ok": False}


@mcp.tool()
def flutter_create(project_name: str, org: str = "com.example") -> dict:
    """Create a new Flutter project."""
    path = f"{WORK_DIR}/{project_name}"
    return _run(
        [FLUTTER_BIN, "create", "--org", org, "--no-analytics", project_name],
        cwd=WORK_DIR,
        timeout=120,
    ) | {"project_path": path}


@mcp.tool()
def flutter_pub_get(project_path: str) -> dict:
    """Run flutter pub get in a project directory."""
    return _run([FLUTTER_BIN, "pub", "get", "--no-analytics"], cwd=project_path)


@mcp.tool()
def flutter_analyze(project_path: str) -> dict:
    """Run flutter analyze on a project."""
    return _run([FLUTTER_BIN, "analyze", "--no-analytics"], cwd=project_path, timeout=120)


@mcp.tool()
def flutter_test(project_path: str, test_file: str = "") -> dict:
    """Run flutter tests. Optionally specify a single test file."""
    cmd = [FLUTTER_BIN, "test", "--no-analytics"]
    if test_file:
        cmd.append(test_file)
    return _run(cmd, cwd=project_path, timeout=300)


@mcp.tool()
def flutter_build_apk(project_path: str, mode: str = "debug") -> dict:
    """Build an Android APK. mode: debug | release | profile."""
    result = _run(
        [FLUTTER_BIN, "build", "apk", f"--{mode}", "--no-analytics"],
        cwd=project_path,
        timeout=600,
    )
    apk_path = f"{project_path}/build/app/outputs/flutter-apk/app-{mode}.apk"
    result["apk_path"] = apk_path if Path(apk_path).exists() else None
    return result


@mcp.tool()
def flutter_build_aab(project_path: str, mode: str = "release") -> dict:
    """Build an Android App Bundle (.aab). mode: debug | release | profile."""
    result = _run(
        [FLUTTER_BIN, "build", "appbundle", f"--{mode}", "--no-analytics"],
        cwd=project_path,
        timeout=600,
    )
    aab_path = f"{project_path}/build/app/outputs/bundle/{mode}/app-{mode}.aab"
    result["aab_path"] = aab_path if Path(aab_path).exists() else None
    return result


@mcp.tool()
def flutter_doctor() -> dict:
    """Run flutter doctor to check the environment."""
    return _run([FLUTTER_BIN, "doctor", "--no-version-check", "--no-analytics"])


@mcp.tool()
def flutter_format(project_path: str) -> dict:
    """Format all Dart files in a project."""
    return _run([FLUTTER_BIN, "format", "."], cwd=project_path)


@mcp.tool()
def flutter_upgrade() -> dict:
    """Upgrade Flutter to the latest stable version."""
    return _run([FLUTTER_BIN, "upgrade", "--no-analytics"], timeout=300)


@mcp.tool()
def adb_devices() -> dict:
    """List connected Android devices and emulators."""
    return _run([ADB_BIN, "devices", "-l"])


@mcp.tool()
def adb_install(project_path: str, device_id: str = "", mode: str = "debug") -> dict:
    """Install APK on a connected device. Builds APK first if needed."""
    apk_path = f"{project_path}/build/app/outputs/flutter-apk/app-{mode}.apk"
    if not Path(apk_path).exists():
        build = flutter_build_apk(project_path, mode)
        if not build["ok"]:
            return build
    cmd = [ADB_BIN]
    if device_id:
        cmd += ["-s", device_id]
    cmd += ["install", "-r", apk_path]
    return _run(cmd, timeout=120)


@mcp.tool()
def adb_shell(command: str, device_id: str = "") -> dict:
    """Run an adb shell command on a connected device."""
    cmd = [ADB_BIN]
    if device_id:
        cmd += ["-s", device_id]
    cmd += ["shell"] + command.split()
    return _run(cmd, timeout=60)


@mcp.tool()
def adb_logcat(device_id: str = "", lines: int = 100) -> dict:
    """Get the last N lines of device logcat."""
    cmd = [ADB_BIN]
    if device_id:
        cmd += ["-s", device_id]
    cmd += ["logcat", "-d", "-T", str(lines)]
    return _run(cmd, timeout=30)


@mcp.tool()
def list_projects() -> dict:
    """List all Flutter projects in the work directory."""
    projects = []
    for p in Path(WORK_DIR).iterdir():
        if p.is_dir() and (p / "pubspec.yaml").exists():
            projects.append(str(p))
    return {"projects": projects, "work_dir": WORK_DIR}


@mcp.tool()
def write_dart_file(project_path: str, relative_path: str, content: str) -> dict:
    """Write or overwrite a Dart/file inside a Flutter project."""
    full_path = Path(project_path) / relative_path
    full_path.parent.mkdir(parents=True, exist_ok=True)
    full_path.write_text(content)
    return {"ok": True, "path": str(full_path)}


@mcp.tool()
def read_file(project_path: str, relative_path: str) -> dict:
    """Read a file from inside a Flutter project."""
    full_path = Path(project_path) / relative_path
    if not full_path.exists():
        return {"ok": False, "error": "File not found", "path": str(full_path)}
    return {"ok": True, "content": full_path.read_text(), "path": str(full_path)}


@mcp.tool()
def sdkmanager_list() -> dict:
    """List installed and available Android SDK packages."""
    return _run(
        [f"{ANDROID_HOME}/cmdline-tools/latest/bin/sdkmanager", "--list"],
        timeout=60,
    )


@mcp.tool()
def sdkmanager_install(package: str) -> dict:
    """Install an Android SDK package, e.g. 'platforms;android-35'."""
    return _run(
        [f"{ANDROID_HOME}/cmdline-tools/latest/bin/sdkmanager", package],
        timeout=300,
    )


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
