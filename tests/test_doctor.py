"""Doctor output formatting and check flow, using fakes instead of a device."""

from hingeautopilot.device import DeviceSummary
from hingeautopilot.doctor import Check, collect_checks, format_report


class FakeDevice:
    """Stand-in for a uiautomator2 Device. Methods match what doctor calls."""

    serial = "emulator-5554"

    def __init__(
        self,
        *,
        hierarchy: str = "<hierarchy rotation='0'></hierarchy>",
        hinge: bool = True,
        package: str = "co.hinge.app",
    ) -> None:
        self._hierarchy = hierarchy
        self._hinge = hinge
        self._package = package

    def dump_hierarchy(self) -> str:
        return self._hierarchy

    def app_info(self, package: str) -> dict[str, str] | None:
        if self._hinge and package == "co.hinge.app":
            return {"label": "Hinge"}
        return None

    def app_current(self) -> dict[str, str]:
        return {"package": self._package, "activity": ".MainActivity"}

    def window_size(self) -> tuple[int, int]:
        return (1080, 2400)

    @property
    def info(self) -> dict[str, str]:
        return {"productName": "Pixel 7"}


def test_format_report_lists_each_check_and_success_line() -> None:
    text = format_report(
        [
            Check("ADB found", "ok", r"C:\Android\Sdk\platform-tools\adb.exe"),
            Check(
                "Device connected", "ok", "Pixel 7 (emulator-5554), screen 1080x2400"
            ),
            Check("uiautomator2 agent ready", "ok", "UI hierarchy dump succeeded."),
            Check("Hinge package installed", "ok", "co.hinge.app"),
            Check("Current foreground app", "info", "co.hinge.app / .MainActivity"),
        ]
    )
    assert text.startswith("HingeAutoPilot doctor")
    assert "[OK] ADB found: C:\\Android\\Sdk\\platform-tools\\adb.exe" in text
    assert "[INFO] Current foreground app: co.hinge.app / .MainActivity" in text
    assert "All required checks passed." in text


def test_format_report_counts_failures() -> None:
    text = format_report(
        [
            Check("ADB found", "fail", "adb is not on PATH."),
            Check("Device connected", "skip", "ADB is missing"),
        ]
    )
    assert "[FAIL] ADB found: adb is not on PATH." in text
    assert "[SKIP] Device connected: ADB is missing" in text
    assert "1 check(s) failed." in text


def test_collect_checks_with_fakes_reports_a_healthy_emulator() -> None:
    fake = FakeDevice()
    checks = collect_checks(
        find_adb=lambda: "/fake/adb",
        list_devices=lambda: [("emulator-5554", "device")],
        connect=lambda: fake,
        summarize=lambda _device: DeviceSummary(
            serial="emulator-5554",
            model="Pixel 7",
            width=1080,
            height=2400,
        ),
        agent_ready=lambda device: "<hierarchy" in device.dump_hierarchy(),
        hinge_installed=lambda device: bool(device.app_info("co.hinge.app")),
        foreground_app=lambda device: (
            device.app_current()["package"],
            device.app_current()["activity"],
        ),
    )
    names_and_status = [(check.name, check.status) for check in checks]
    assert names_and_status == [
        ("ADB found", "ok"),
        ("Device connected", "ok"),
        ("uiautomator2 agent ready", "ok"),
        ("Hinge package installed", "ok"),
        ("Current foreground app", "info"),
    ]
    report = format_report(checks)
    assert "Pixel 7 (emulator-5554), screen 1080x2400" in report
    assert "All required checks passed." in report


def test_collect_checks_skips_later_lines_when_adb_is_missing() -> None:
    checks = collect_checks(find_adb=lambda: None)
    assert checks[0] == Check(
        "ADB found",
        "fail",
        "adb is not on PATH. See docs/setup-windows.md.",
    )
    assert all(check.status == "skip" for check in checks[1:])
    assert "1 check(s) failed." in format_report(checks)
