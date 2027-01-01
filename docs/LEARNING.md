# Learning notes: how Milestone 0 fits together

This project will become an MCP server. Milestone 0 does not build that server yet. It only proves that Python on your Windows PC can see an Android screen. These notes explain the pieces in plain language.

## ADB, in one paragraph

**ADB** (Android Debug Bridge) is a small command-line program from Google. After you install Android SDK Platform-Tools and put them on PATH, `adb devices` lists every emulator or USB phone the PC can talk to. Other tools, including Python libraries, send their requests through ADB: start an app, copy a file, take a screenshot, run a shell command on the device. If `adb` is missing or the emulator is not listed as `device`, nothing else in this repo can work. That is why `doctor` checks ADB first.

## uiautomator2, in one paragraph

**uiautomator2** is a Python library. On first connect it installs a helper on the Android device and talks to that helper over ADB. The helper can dump the **UI hierarchy**: an XML tree of what is on screen (buttons, labels, resource ids, bounds). It can also tap, type, and swipe. HingeAutoPilot uses the tree to read profile text when Hinge exposes it, and screenshots when a photo or a stubborn widget is easier to see than to parse. You do not write Java or Kotlin. You call Python methods such as `dump_hierarchy()` and `screenshot()`.

## How the M0 files work together

```text
You (PowerShell)
    │
    ├─ docs/setup-windows.md     install emulator, ADB, Hinge
    │
    ├─ python -m hingeautopilot.doctor
    │       │
    │       └─ device.py  →  ADB  →  emulator or USB phone
    │                         └─ uiautomator2 helper on the device
    │
    └─ python scripts/dump_screen.py
            └─ same device.py connection
                  ├─ captures/<time>.png   picture of the screen
                  └─ captures/<time>.xml   UI tree of that same moment
```

- `device.py` is the only module that knows how to find ADB, pick a serial, and connect. Doctor and the dump script both call it, so connection rules live in one place.
- `doctor` (`python -m hingeautopilot.doctor`) is a health check. It prints ADB, device, uiautomator2 agent, Hinge installed, and the foreground app. Run it whenever something feels disconnected.
- `scripts/dump_screen.py` is a development tool. It saves evidence you can open in an editor. Milestone 0's checkpoint is to dump the Hinge discover feed and later commit sanitized copies under `fixtures/`.
- `captures/` and `logs/` stay gitignored. They can contain faces and profile text.

The emulator is the default device. If Hinge refuses to run there, a cheap Android phone over USB ADB uses the same Python code. ADB does not care whether the serial says `emulator-5554` or a phone id.

## What you can try on your PC

From the repo folder, in native Windows PowerShell (not WSL), with the emulator booted:

```powershell
uv sync
uv run python -m hingeautopilot.doctor
uv run python scripts/dump_screen.py
```

Doctor should end with `All required checks passed.` The dump script should print two paths under `captures/`. Open the XML and search for text you can see on the Hinge profile, such as a first name. If the XML has that text, the rest of the project has something to parse.

## How this grows into an MCP server in M3

An **MCP server** is a small program that an agent chat (Claude Desktop, Cursor) starts and talks to. The chat model does not tap the emulator itself. It calls named tools. This repo's later tools are `status`, `read_profile`, `like`, `skip`, and `dismiss_popup`.

The path from M0 to that server:

1. **M0 (now):** connect, health-check, dump screen. Prove Hinge is readable.
2. **M1:** turn a dump into a screen label (`discover`, `paywall`, `popup`, …) using selectors in one file.
3. **M2:** turn the discover screen into structured profile data: name, prompts, first photo.
4. **M3:** wrap `status` and `read_profile` in the official Python MCP SDK, stdio transport, command `hingeautopilot-mcp`. The agent chat reads a profile; it still cannot like or skip.
5. **M4 and after:** add actions, dry-run, pacing, and the decision log.

M0's `device.py` stays the bottom of that stack. MCP tools will call the same connect helper. They will not open a second, different path to the emulator.

The server makes no dating decisions. It only reports what is on screen and performs the tap the agent asked for. Judgment stays in the agent chat, guided later by `preferences.md`.
