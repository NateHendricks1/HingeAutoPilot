"""Health check you can run before any real Hinge session.

Usage (from the repo root, native Windows, emulator already started):

    uv run python -m hingeautopilot.doctor

Each line is independent enough to tell you *where* setup broke: ADB missing,
emulator not booted, helper agent not running, Hinge not installed, or simply
which app is on screen right now.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from hingeautopilot import device as device_mod


@dataclass(frozen=True)
class Check:
    """One doctor line. status is ok, fail, skip, or info."""

    name: str
    status: str
    detail: str


def format_report(checks: list[Check]) -> str:
    """Turn check results into a readable block. Pure function: easy to test."""
    labels = {"ok": "OK", "fail": "FAIL", "skip": "SKIP", "info": "INFO"}
    lines = ["HingeAutoPilot doctor", ""]
    for check in checks:
        label = labels.get(check.status, check.status.upper())
        lines.append(f"[{label}] {check.name}: {check.detail}")

    failed = [check for check in checks if check.status == "fail"]
    lines.append("")
    if failed:
        lines.append(
            f"{len(failed)} check(s) failed. Fix the first FAIL, then run doctor again."
        )
    else:
        lines.append("All required checks passed.")
    return "\n".join(lines)


def collect_checks(
    *,
    find_adb: Callable[[], str | None] = device_mod.find_adb,
    list_devices: Callable[[], list[tuple[str, str]]] = device_mod.list_adb_devices,
    connect: Callable[[], Any] = device_mod.connect,
    summarize: Callable[[Any], device_mod.DeviceSummary] = device_mod.summarize,
    agent_ready: Callable[[Any], bool] = device_mod.agent_ready,
    hinge_installed: Callable[[Any], bool] = device_mod.hinge_installed,
    foreground_app: Callable[
        [Any], tuple[str | None, str | None]
    ] = device_mod.foreground_app,
) -> list[Check]:
    """Run the live checks. Tests pass fakes so this works with no emulator."""
    checks: list[Check] = []

    adb_path = find_adb()
    if adb_path is None:
        checks.append(
            Check(
                "ADB found",
                "fail",
                "adb is not on PATH. See docs/setup-windows.md.",
            )
        )
        checks.extend(_skipped_after("ADB found", "ADB is missing"))
        return checks

    checks.append(Check("ADB found", "ok", adb_path))

    try:
        devices = list_devices()
    except device_mod.DeviceError as exc:
        checks.append(Check("Device connected", "fail", str(exc)))
        checks.extend(_skipped_after("Device connected", "no device"))
        return checks

    try:
        serial = device_mod.choose_serial(devices)
    except device_mod.DeviceError as exc:
        checks.append(Check("Device connected", "fail", str(exc)))
        checks.extend(_skipped_after("Device connected", "no device"))
        return checks

    try:
        connected = connect()
        summary = summarize(connected)
    except Exception as exc:
        checks.append(
            Check(
                "Device connected",
                "fail",
                f"ADB saw {serial}, but uiautomator2 could not connect: {exc}",
            )
        )
        checks.extend(
            _skipped_after("Device connected", "uiautomator2 did not connect")
        )
        return checks

    checks.append(Check("Device connected", "ok", summary.describe()))

    try:
        ready = agent_ready(connected)
    except Exception as exc:
        checks.append(
            Check("uiautomator2 agent ready", "fail", f"UI dump failed: {exc}")
        )
        checks.extend(_skipped_after("uiautomator2 agent ready", "agent is not ready"))
        return checks

    if not ready:
        checks.append(
            Check(
                "uiautomator2 agent ready",
                "fail",
                "connected, but the UI hierarchy dump was empty.",
            )
        )
        checks.extend(_skipped_after("uiautomator2 agent ready", "agent is not ready"))
        return checks

    checks.append(
        Check(
            "uiautomator2 agent ready",
            "ok",
            "UI hierarchy dump succeeded.",
        )
    )

    if hinge_installed(connected):
        checks.append(
            Check(
                "Hinge package installed",
                "ok",
                device_mod.HINGE_PACKAGE,
            )
        )
    else:
        checks.append(
            Check(
                "Hinge package installed",
                "fail",
                f"{device_mod.HINGE_PACKAGE} is not installed. "
                "Install Hinge from the Play Store.",
            )
        )

    package, activity = foreground_app(connected)
    if package:
        detail = package if not activity else f"{package} / {activity}"
        if package != device_mod.HINGE_PACKAGE:
            detail += " (open Hinge before dumping the discover feed)"
        checks.append(Check("Current foreground app", "info", detail))
    else:
        checks.append(
            Check(
                "Current foreground app",
                "fail",
                "could not read the foreground app.",
            )
        )

    return checks


# Names in the order doctor prints them. Used to SKIP whatever could not run.
_CHECK_ORDER = (
    "ADB found",
    "Device connected",
    "uiautomator2 agent ready",
    "Hinge package installed",
    "Current foreground app",
)


def _skipped_after(failed_name: str, reason: str) -> list[Check]:
    """Mark every check after `failed_name` as SKIP, with the same reason."""
    start = _CHECK_ORDER.index(failed_name) + 1
    return [Check(name, "skip", reason) for name in _CHECK_ORDER[start:]]


def checks_passed(checks: list[Check]) -> bool:
    return not any(check.status == "fail" for check in checks)


def main() -> int:
    checks = collect_checks()
    print(format_report(checks))
    return 0 if checks_passed(checks) else 1


if __name__ == "__main__":
    raise SystemExit(main())
