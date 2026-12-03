"""Waydroid properties, Google device registration, and local diagnostics."""

from __future__ import annotations

import argparse
import json
import os
import platform
import re
import subprocess
import sys
from http.client import HTTPException
from pathlib import Path
from urllib.request import Request, urlopen

APP_VERSION = (0, 1, 0)  # Keep in sync with the GitHub release tag.
GITHUB_REPOSITORY = "amuileum07/auto_setting_waydroid"
BOOL_PROPS = ("multi_windows", "reverse_scrolling", "suspend", "invert_colors")
PACKAGE_PROPS = ("fake_wifi", "fake_touch")
PROP_NAMES = BOOL_PROPS + PACKAGE_PROPS
GOOGLE_REGISTRATION_URL = "https://www.google.com/android/uncertified"
WAYDROID_DIR = Path("/var/lib/waydroid")
GSF_QUERY = """\
db=/data/data/com.google.android.gsf/databases/gservices.db
if [ ! -f "$db" ]; then
    packages=$(pm path com.google.android.gsf 2>/dev/null)
    case "$packages" in
        package:*) echo GSF_PENDING ;;
        *) echo GSF_MISSING ;;
    esac
    exit
fi
id=$(sqlite3 -readonly "$db" "SELECT value FROM main WHERE name = 'android_id';") || exit "$?"
printf 'GSF_ID:%s\\n' "$id"
"""


def get_update_url() -> str | None:
    """Return the GitHub page for a newer stable release, if available."""
    request = Request(
        f"https://api.github.com/repos/{GITHUB_REPOSITORY}/releases/latest",
        headers={"Accept": "application/vnd.github+json"},
    )
    try:
        with urlopen(request, timeout=5) as response:
            release = json.load(response)
    except (OSError, HTTPException, ValueError):
        return None

    tag = release.get("tag_name") if isinstance(release, dict) else None
    if not isinstance(tag, str):
        return None
    version = re.fullmatch(r"v?([0-9]+)\.([0-9]+)\.([0-9]+)", tag)
    if version and tuple(map(int, version.groups())) > APP_VERSION:
        return f"https://github.com/{GITHUB_REPOSITORY}/releases/tag/{tag}"
    return None


class ToolError(RuntimeError):
    """An error the GUI or CLI can show directly."""

    def __init__(self, message: str, translation_key: str = "") -> None:
        super().__init__(message)
        self.translation_key = translation_key


def _run(
    *command: str, timeout: int = 4, interactive: bool = False
) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(
            command, stdin=None if interactive else subprocess.DEVNULL,
            capture_output=True, encoding="utf-8", errors="replace", timeout=timeout,
        )
    except FileNotFoundError as exc:
        raise ToolError(f"{command[0]} is unavailable.") from exc
    except subprocess.TimeoutExpired as exc:
        raise ToolError(f"{command[0]} timed out.") from exc
    except OSError as exc:
        raise ToolError(str(exc)) from exc


def _fields(text: str, separator: str) -> dict[str, str]:
    fields = {}
    for line in text.splitlines():
        key, found, value = line.partition(separator)
        if found:
            fields[key.strip()] = value.strip()
    return fields


def _require_session() -> None:
    result = _run("waydroid", "status")
    if result.returncode or _fields(result.stdout, ":").get("Session") != "RUNNING":
        raise ToolError("Launch Waydroid and wait for Android to start.", "start_waydroid")


def _prop(action: str, name: str, *args: str) -> str:
    result = _run("waydroid", "prop", action, f"persist.waydroid.{name}", *args)
    output = result.stdout.strip()
    if (
        result.returncode or result.stderr.strip() or (action == "set" and output)
        or "\n" in output
        or any(msg in output.lower() for msg in (
            "session is stopped", "not initialized", "failed to access iplatform service"
        ))
    ):
        raise ToolError((result.stderr.strip() or output or f"Waydroid returned {result.returncode}.")[:500])
    return output


def read_props() -> dict[str, str]:
    """Read the values shown by the Props panel, including unset values."""
    _require_session()
    return {name: _prop("get", name) for name in PROP_NAMES}


def apply_props(values: dict[str, str]) -> None:
    """Validate the whole edit before writing and verify each update."""
    for name, value in values.items():
        if name in BOOL_PROPS and value in ("", "true", "false"):
            continue
        if name in PACKAGE_PROPS and (
            not value or (len(value) <= 91 and re.fullmatch(r"[a-zA-Z0-9_.*]+(,[a-zA-Z0-9_.*]+)*", value))
        ):
            continue
        raise ToolError(f"Invalid value for persist.waydroid.{name}.")

    _require_session()
    saved = []
    for name, value in values.items():
        try:
            if _prop("get", name) != value:
                _prop("set", name, value)
                if _prop("get", name) != value:
                    raise ToolError("Waydroid did not return the requested value.")
        except ToolError as exc:
            previous = f"\nVerified settings: {', '.join(saved)}" if saved else ""
            raise ToolError(f"persist.waydroid.{name}: {exc}{previous}") from exc
        saved.append(name)


def get_device_id(*, graphical: bool = False) -> str:
    """Read the decimal Google Services Framework ID for this container."""
    _require_session()
    command = ("waydroid", "shell", "--", "sh", "-c", GSF_QUERY)
    if graphical:
        auth_error = ToolError(
            "Desktop authorization is unavailable. Run 'python3 waydroid_tools.py device-id' in a terminal.",
            "gsf_auth_failed",
        )
        try:
            result = _run("pkexec", "--disable-internal-agent", *command, timeout=120)
        except ToolError as exc:
            raise auth_error from exc
        if result.returncode == 126:
            raise ToolError("Administrator authentication was canceled.", "gsf_auth_canceled")
        if result.returncode == 127:
            raise auth_error
    else:
        result = _run("sudo", *command, timeout=120, interactive=True)

    lines = result.stdout.splitlines()
    if result.returncode == 0 and "GSF_MISSING" in lines:
        raise ToolError("Install a Waydroid GAPPS image to use Google Play.", "gsf_missing")
    if result.returncode == 0 and any(line in lines for line in ("GSF_PENDING", "GSF_ID:", "GSF_ID:0")):
        raise ToolError("Open Google Play in Waydroid and try again after it starts.", "gsf_pending")
    for line in lines:
        match = re.fullmatch(r"GSF_ID:([0-9]{1,20})", line)
        if result.returncode == 0 and match and int(match[1]) > 0:
            return match[1]
    raise ToolError(
        "Unable to read the Google Services Framework ID. Check that Waydroid is running and has SQLite.",
        "gsf_read_error",
    )


def _report_command(*command: str) -> str:
    try:
        result = _run(*command)
        return result.stdout.strip() if result.returncode == 0 else ""
    except ToolError:
        return ""


def _read_file(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace").strip()
    except OSError:
        return ""


def _log_excerpt(path: Path) -> str:
    try:
        with path.open("rb") as log:
            size = log.seek(0, os.SEEK_END)
            log.seek(max(0, size - 32_768))
            lines = log.read(32_768).decode("utf-8", errors="replace").splitlines()
    except OSError:
        return "Unavailable. Check access to the Waydroid host log."
    if size > 32_768:
        lines = lines[1:]

    sensitive = re.compile(
        r"\b(?:android[ _-]?id|gsf[ _-]?id|device[ _-]?id|serial(?:no| number)?|password|"
        r"token|authorization|cookie|api[ _-]?key|session user|ip address)\b",
        re.IGNORECASE,
    )
    excerpt = []
    for line in lines[-80:]:
        if sensitive.search(line):
            excerpt.append("[redacted line]")
            continue
        line = line.replace(str(Path.home()), "~")
        line = re.sub(r"(?<=/home/)[^/\s]+|(?<=/run/user/)[0-9]+", "[user]", line)
        line = re.sub(r"\b[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}\b", "[email]", line)
        line = re.sub(r"\b(?:[0-9]{1,3}\.){3}[0-9]{1,3}\b", "[IP]", line)
        line = re.sub(r"\b(?:[0-9a-f]{2}[:-]){5}[0-9a-f]{2}\b", "[MAC]", line, flags=re.IGNORECASE)
        excerpt.append(line)
    return "\n".join(excerpt) or "(empty)"


def build_report(*, include_logs: bool = False) -> str:
    """Collect a bounded report without requesting administrator access."""
    distro = _fields(_read_file(Path("/etc/os-release")), "=")
    distro_id = distro.get("ID", "").strip('"')
    distro_version = distro.get("VERSION_ID", "").strip('"')
    session = os.environ.get("XDG_SESSION_TYPE", "")
    config = _fields(_read_file(WAYDROID_DIR / "waydroid.cfg"), "=")
    image = re.search(r"/(VANILLA|GAPPS|FOSS)\.json$", config.get("system_ota", ""))
    revision = _report_command("git", "-C", str(Path(__file__).resolve().parent), "rev-parse", "--short", "HEAD")
    version = _report_command("waydroid", "--version")
    status = _fields(_report_command("waydroid", "status"), ":")
    service = _fields(_report_command(
        "systemctl", "show", "--no-pager", "-p", "LoadState", "-p", "ActiveState",
        "-p", "SubState", "-p", "Result", "waydroid-container.service",
    ), "=")
    forwarding = _read_file(Path("/proc/sys/net/ipv4/ip_forward"))
    binder = [
        path for path in ("/dev/binder", "/dev/anbox-binder", "/dev/waydroid-binder", "/dev/binderfs")
        if Path(path).exists()
    ]

    lines = [
        "Waydroid Auto Setup Suite diagnostic report",
        f"Suite revision: {revision if re.fullmatch(r'[0-9a-f]{7,40}', revision) else 'unavailable'}",
        f"Distribution: {distro_id or 'unavailable'} {distro_version}".rstrip(),
        f"Kernel and architecture: {platform.release()} ({platform.machine()})",
        f"Desktop session: {session if session in ('wayland', 'x11', 'tty') else 'unavailable'}",
        f"Waydroid version: {version if re.fullmatch(r'[0-9][0-9a-zA-Z.+~-]{0,30}', version) else 'unavailable'}",
        f"Android image: {image[1] if image else 'custom or unavailable'}",
    ]
    for name in ("Session", "Container", "Vendor type"):
        value = status.get(name, "")
        lines.append(f"Waydroid {name.lower()}: {value if re.fullmatch(r'[A-Z0-9_]{1,30}', value) else 'unavailable'}")
    for name in ("LoadState", "ActiveState", "SubState", "Result"):
        value = service.get(name, "")
        lines.append(f"Container service {name}: {value if re.fullmatch(r'[a-z0-9-]{1,30}', value) else 'unavailable'}")
    lines.extend([
        f"Binder device paths: {', '.join(binder) or 'none detected'}",
        f"waydroid0 bridge: {'present' if Path('/sys/class/net/waydroid0').exists() else 'absent'}",
        f"IPv4 forwarding: {forwarding if forwarding in ('0', '1') else 'unavailable'}",
    ])
    if include_logs:
        lines.extend(["", "Recent Waydroid host log (review before sharing)", _log_excerpt(WAYDROID_DIR / "waydroid.log")])
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("device-id", help="Print the Google Services Framework Android ID.")
    report = commands.add_parser("report", help="Print a local diagnostic report.")
    report.add_argument("--include-logs", action="store_true", help="Append a recent Waydroid host log excerpt.")
    args = parser.parse_args()
    try:
        if args.command == "device-id":
            print(get_device_id())
        else:
            print(build_report(include_logs=args.include_logs), end="")
    except ToolError as exc:
        print(exc, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
