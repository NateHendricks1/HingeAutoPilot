"""Connect to the Android emulator (or a USB phone) and read basic facts.

ADB is the cable between this PC and Android. uiautomator2 sits on top of ADB:
it installs a small helper on the device, then lets Python ask "what is on
screen?" and later tap buttons. This module only connects and reports identity.
Taps and profile reading come in later milestones.
"""

from __future__ import annotations

import os
import shutil
import subprocess
from dataclasses import dataclass
from typing import Any

# Hinge's Play Store id. `adb shell pm path co.hinge.app` uses the same string.
HINGE_PACKAGE = "co.hinge.app"


class DeviceError(RuntimeError):
    """Raised when we cannot find ADB or cannot talk to a device."""


@dataclass(frozen=True)
class DeviceSummary:
    """The few facts a human (or doctor) needs to confirm the right screen."""

    serial: str
    model: str
    width: int
    height: int

    def describe(self) -> str:
        return f"{self.model} ({self.serial}), screen {self.width}x{self.height}"


def find_adb() -> str | None:
    """Return the adb executable path, or None if it is not on PATH.

    shutil.which respects PATHEXT on Windows, so this finds adb.exe too.
    """
    return shutil.which("adb")


def parse_adb_devices(output: str) -> list[tuple[str, str]]:
    """Parse `adb devices` text into (serial, state) pairs.

    Example line: ``emulator-5554\\tdevice``. We skip the header and blank
    lines. State is usually ``device``, ``offline``, or ``unauthorized``.
    """
    rows: list[tuple[str, str]] = []
    for raw_line in output.splitlines():
        line = raw_line.strip()
        if not line or line.lower().startswith("list of devices"):
            continue
        parts = line.split()
        if len(parts) < 2:
            continue
        rows.append((parts[0], parts[1]))
    return rows


def list_adb_devices(adb_path: str | None = None) -> list[tuple[str, str]]:
    """Ask ADB which phones/emulators it can see."""
    adb = adb_path or find_adb()
    if adb is None:
        raise DeviceError(
            "adb was not found on PATH. Install Android SDK Platform-Tools "
            "and add the platform-tools folder to PATH (see docs/setup-windows.md)."
        )
    try:
        completed = subprocess.run(
            [adb, "devices"],
            check=False,
            capture_output=True,
            text=True,
            timeout=15,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise DeviceError(f"failed to run `{adb} devices`: {exc}") from exc

    if completed.returncode != 0:
        stderr = (completed.stderr or "").strip() or "no error text"
        raise DeviceError(f"`adb devices` failed: {stderr}")
    return parse_adb_devices(completed.stdout)


def ready_serials(devices: list[tuple[str, str]]) -> list[str]:
    """Serials whose state is `device`, meaning ADB can actually talk to them."""
    return [serial for serial, state in devices if state == "device"]


def choose_serial(devices: list[tuple[str, str]], requested: str | None = None) -> str:
    """Pick one ready device.

    If ANDROID_SERIAL is set, or the caller passed a serial, use that. Otherwise
    require exactly one ready device so we never dump the wrong screen.
    """
    wanted = requested or os.environ.get("ANDROID_SERIAL") or None
    ready = ready_serials(devices)

    if wanted:
        states = {serial: state for serial, state in devices}
        if wanted not in states:
            raise DeviceError(
                f"device {wanted!r} is not in `adb devices`. "
                f"Visible: {devices or 'none'}."
            )
        if states[wanted] != "device":
            raise DeviceError(
                f"device {wanted!r} is {states[wanted]!r}, not ready. "
                "Wait for the emulator home screen, or accept the USB debugging "
                "prompt on a phone."
            )
        return wanted

    if not ready:
        visible = ", ".join(f"{serial} ({state})" for serial, state in devices)
        raise DeviceError(
            "no ready Android device. Start the emulator or plug in a phone, "
            f"then run `adb devices`. Visible: {visible or 'none'}."
        )
    if len(ready) > 1:
        raise DeviceError(
            "more than one device is ready: "
            + ", ".join(ready)
            + ". Unplug extras, or set ANDROID_SERIAL to the one you want."
        )
    return ready[0]


def connect(serial: str | None = None) -> Any:
    """Connect uiautomator2 to the chosen device and return its Device object.

    The first connection may take a few seconds: uiautomator2 pushes a helper
    app to the emulator and starts it. Later calls reuse that helper.
    """
    # Imported here so unit tests can import this module without needing a
    # device, and so a missing optional extra would fail at connect time.
    import uiautomator2 as u2

    devices = list_adb_devices()
    chosen = choose_serial(devices, requested=serial)
    try:
        # timeout is how long uiautomator2 waits for ADB to answer.
        return u2.connect(chosen, timeout=15)
    except Exception as exc:  # uiautomator2 raises several library-specific types
        raise DeviceError(f"uiautomator2 could not connect to {chosen}: {exc}") from exc


def summarize(device: Any) -> DeviceSummary:
    """Read model, serial, and screen size from an already connected device."""
    info = device.info or {}
    width, height = device.window_size()
    model = str(info.get("productName") or info.get("model") or "unknown-model")
    serial = str(getattr(device, "serial", None) or info.get("serial") or "unknown")
    return DeviceSummary(
        serial=serial,
        model=model,
        width=int(width),
        height=int(height),
    )


def hinge_installed(device: Any, package: str = HINGE_PACKAGE) -> bool:
    """Return True if Hinge is installed on this device."""
    try:
        info = device.app_info(package)
    except Exception:
        return False
    return bool(info)


def foreground_app(device: Any) -> tuple[str | None, str | None]:
    """Return (package, activity) of the app currently on screen."""
    current = device.app_current() or {}
    package = current.get("package")
    activity = current.get("activity")
    return (
        str(package) if package else None,
        str(activity) if activity else None,
    )


def agent_ready(device: Any) -> bool:
    """Return True if the on-device uiautomator2 helper can dump the UI tree.

    dump_hierarchy is the same call later milestones use to read profile text,
    so a successful dump is a practical "agent ready" check.
    """
    xml = device.dump_hierarchy()
    return bool(xml) and "<hierarchy" in xml
