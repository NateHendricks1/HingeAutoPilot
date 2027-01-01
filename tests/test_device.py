"""Device helpers that do not need a real emulator."""

import pytest

from hingeautopilot.device import (
    DeviceError,
    choose_serial,
    parse_adb_devices,
    ready_serials,
)

SAMPLE_ADB_DEVICES = """\
List of devices attached
emulator-5554\tdevice
0123456789ABCDEF\tunauthorized

"""


def test_parse_adb_devices_reads_serial_and_state() -> None:
    rows = parse_adb_devices(SAMPLE_ADB_DEVICES)
    assert rows == [
        ("emulator-5554", "device"),
        ("0123456789ABCDEF", "unauthorized"),
    ]


def test_ready_serials_keeps_only_device_state() -> None:
    rows = parse_adb_devices(SAMPLE_ADB_DEVICES)
    assert ready_serials(rows) == ["emulator-5554"]


def test_choose_serial_picks_the_only_ready_device() -> None:
    rows = parse_adb_devices(SAMPLE_ADB_DEVICES)
    assert choose_serial(rows) == "emulator-5554"


def test_choose_serial_errors_when_nothing_is_ready() -> None:
    with pytest.raises(DeviceError, match="no ready Android device"):
        choose_serial([("emulator-5554", "offline")])


def test_choose_serial_errors_when_two_devices_are_ready() -> None:
    rows = [("emulator-5554", "device"), ("phone-1", "device")]
    with pytest.raises(DeviceError, match="more than one device"):
        choose_serial(rows)
