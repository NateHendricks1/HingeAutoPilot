"""Save what is on the Android screen right now, for development.

Milestone 0 uses this to answer: can we see Hinge's UI at all? Later milestones
read the same two artifacts (a picture, and the XML tree of on-screen widgets)
when they classify screens and parse profiles.

Usage, from the repo root, with the emulator running:

    uv run python scripts/dump_screen.py

Writes two files into captures/, which is gitignored:

    captures/20270101-231500.png
    captures/20270101-231500.xml
"""

from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path

from hingeautopilot.device import DeviceError, connect, summarize

# Repo root is one folder above scripts/. captures/ lives there so dumps stay
# next to logs/ and never get committed by accident (.gitignore covers it).
REPO_ROOT = Path(__file__).resolve().parents[1]
CAPTURES_DIR = REPO_ROOT / "captures"


def timestamp() -> str:
    """Local time, safe to use in a Windows filename (no colons)."""
    return datetime.now().strftime("%Y%m%d-%H%M%S")


def dump_screen(captures_dir: Path = CAPTURES_DIR) -> tuple[Path, Path]:
    """Connect, then write a PNG screenshot and a pretty-printed UI XML dump."""
    captures_dir.mkdir(parents=True, exist_ok=True)

    device = connect()
    summary = summarize(device)
    print(f"Connected to {summary.describe()}")

    stamp = timestamp()
    screenshot_path = captures_dir / f"{stamp}.png"
    hierarchy_path = captures_dir / f"{stamp}.xml"

    # screenshot() returns a Pillow image. PNG keeps text sharp for later review.
    image = device.screenshot()
    image.save(screenshot_path)

    # pretty=True indents the XML so a human can read names, prompts, and ids.
    xml = device.dump_hierarchy(pretty=True)
    hierarchy_path.write_text(xml, encoding="utf-8")

    return screenshot_path, hierarchy_path


def main() -> int:
    try:
        screenshot_path, hierarchy_path = dump_screen()
    except DeviceError as exc:
        print(f"Could not dump the screen: {exc}", file=sys.stderr)
        print("Run `uv run python -m hingeautopilot.doctor` for a health check.")
        return 1
    except Exception as exc:
        print(f"Dump failed after connecting: {exc}", file=sys.stderr)
        return 1

    print(f"Screenshot: {screenshot_path}")
    print(f"Hierarchy:  {hierarchy_path}")
    print("Open the XML and search for a name or prompt from the Hinge profile.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
