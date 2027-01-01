"""Smoke test: the package imports without talking to a phone or emulator."""

import hingeautopilot


def test_package_exposes_version() -> None:
    # A version string is enough here. Device tests come later, against saved
    # fixtures, because CI and this cloud environment have no Android device.
    assert hingeautopilot.__version__ == "0.1.0"
