"""Dump-script helpers that do not need a device."""

import importlib.util
from pathlib import Path


def _load_dump_script():
    # scripts/ is not a package, so load the file by path.
    path = Path(__file__).resolve().parents[1] / "scripts" / "dump_screen.py"
    spec = importlib.util.spec_from_file_location("dump_screen", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_timestamp_is_filename_safe() -> None:
    dump_screen = _load_dump_script()
    stamp = dump_screen.timestamp()
    assert len(stamp) == 15  # YYYYMMDD-HHMMSS
    assert stamp[8] == "-"
    assert ":" not in stamp
    assert stamp.replace("-", "").isdigit()
