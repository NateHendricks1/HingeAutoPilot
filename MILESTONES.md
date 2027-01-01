# HingeAutoPilot: Implementation Milestones

Derived from `PRD.md` (v0.2). Each numbered step is meant to be **one small commit** (or a tiny PR). Steps marked 🧑 need Nate on his Windows PC, because only his machine has the emulator and his Hinge login.

Conventions:
- Python 3.11+, managed with `uv`; MCP server built on the official `mcp` Python SDK.
- Android control through `uiautomator2` over ADB.
- Commit messages follow Conventional Commits (`feat:`, `chore:`, `docs:`, `test:`).
- Every UI selector lives in one file (`selectors.py`) so a Hinge update means one diff.

---

## M0: Foundations and emulator spike
Goal: prove Hinge runs on an emulator and that its screen is readable, before writing real features.

1. `docs: add PRD and milestones` (PRD.md, MILESTONES.md)
2. `chore: scaffold python project` (pyproject with uv, `src/hingeautopilot/`, ruff, pytest, `.gitignore` incl. `logs/`, `captures/`, `.env`)
3. `docs: add Windows emulator setup guide` (`docs/setup-windows.md`: Android Studio, a Pixel AVD with a Google Play image, platform-tools/ADB on PATH, installing Hinge from the Play Store)
4. `feat: add device connection helper` (`device.py`: connect to the emulator via `uiautomator2`, report model/serial/screen size; `python -m hingeautopilot.doctor` prints a health check)
5. `feat: add screen dump tool for development` (`scripts/dump_screen.py`: saves a screenshot plus the UI hierarchy XML into `captures/` with a timestamp)
6. 🧑 **Checkpoint:** Nate installs Hinge on the emulator, logs in, runs `doctor` and `dump_screen` on the discover feed, and commits 2 or 3 sanitized captures to `fixtures/` (faces blurred or removed).

**Exit criteria:** Hinge runs and stays logged in on the emulator; the UI hierarchy exposes profile text (name, prompts). If Hinge refuses to run, switch to a cheap Android phone over ADB; nothing after this point changes.

## M1: Reading the screen (`status`)
Goal: always know where we are in the app.

7. `feat: add selectors module` (ids/text patterns for the discover feed, like/skip buttons, comment box, common popups, seeded from the M0 fixtures)
8. `feat: add screen classifier` (`screens.py`: `discover | profile_comment_sheet | out_of_likes | paywall | popup | logged_out | unknown`)
9. `test: screen classifier against fixtures` (runs on saved XML, no device needed)
10. `feat: detect remaining likes when shown` (returns `null` when Hinge doesn't display it)

**Exit criteria:** classifier passes on all fixtures and labels the live discover screen correctly.

## M2: Reading a profile (`read_profile`)
Goal: turn the current profile into structured data.

11. `feat: add Profile data model` (dataclasses: name, age, basics, prompts `[ {item_id, question, answer} ]`, `first_photo {item_id, path}`)
12. `feat: capture first photo` (crop the first photo from a screenshot, save to `captures/`)
13. `feat: scroll and collect prompts` (scroll the profile top to bottom, gather prompts and basics from the UI tree, de-duplicate, scroll back to top)
14. `feat: assign stable item ids` (so `like` can find the same photo/prompt again)
15. `test: profile parsing against fixtures`
16. 🧑 **Checkpoint:** run `read_profile` on 5 live profiles and compare the output to the screen.

**Exit criteria:** on 5 live profiles, name, age, all prompts and the first photo are captured correctly.

## M3: The MCP server (read-only)
Goal: an agent chat can see the feed.

17. `feat: add MCP server entrypoint` (`hingeautopilot-mcp`, stdio transport)
18. `feat: expose status tool`
19. `feat: expose read_profile tool` (returns the first photo as an image content block plus JSON, and appends `preferences.md`)
20. `docs: add example preferences.md` (`preferences.example.md`; the real `preferences.md` is gitignored until Nate writes his)
21. `docs: MCP client config for Claude Desktop and Cursor` (Windows paths)
22. 🧑 **Checkpoint:** connect from Claude Desktop or Cursor and ask "describe the profile on screen".

**Exit criteria:** an agent chat describes the on-screen profile accurately from the tools alone.

## M4: Acting (`skip`, `like`, dry run)
Goal: the agent can act, safely.

23. `feat: add dry-run mode` (env var / flag; every action logs what it *would* do and taps nothing)
24. `feat: add human pacing` (randomized delays between taps, configurable per-session cap)
25. `feat: implement skip`
26. `feat: implement like on a target item with optional comment` (tap the item's heart, type the comment if given, send; verify the next profile loaded)
27. `feat: add dismiss_popup tool`
28. `feat: expose skip, like, dismiss_popup over MCP` (each requires a `reason`)
29. `feat: stop conditions` (tools return a clear `stop` signal on `out_of_likes`, `paywall`, `logged_out`, `unknown`)
30. 🧑 **Checkpoint:** a full dry-run session from chat, then one real skip and one real like with comment.

**Exit criteria:** a dry-run session runs end to end with no manual taps; a real like with comment lands on the intended item.

## M5: Decision log
Goal: Nate can audit every call.

31. `feat: append-only JSONL decision log` (`logs/YYYY-MM-DD.jsonl`: time, name, age, prompts, photo path, decision, item, comment, reason, dry_run)
32. `feat: daily markdown summary` (`python -m hingeautopilot.report` writes `logs/YYYY-MM-DD.md` with thumbnails)
33. `test: log and report`

**Exit criteria:** after a session, the summary shows every decision with its reason.

## M6: Preferences and first real run
Goal: the agent judges like Nate.

34. 🧑 `docs: write preferences.md with Nate` (taste, dealbreakers, playful comment voice, "skip or like without comment on dry profiles", "never spend leftover likes on maybes")
35. `feat: session prompt` (`prompts/run_session.md`: the instruction Nate pastes or selects in his agent chat to run a session)
36. 🧑 **Checkpoint:** one supervised dry-run session, review the log, tune preferences; then the first fully automatic session.

**Exit criteria:** Nate agrees with at least 80% of calls across the first week, and no comment he'd be embarrassed by.

## M7: Open-source release
37. `docs: README` (what it is, demo GIF, architecture, quick start)
38. `docs: disclaimer` (breaks Hinge's terms, risk of ban, use on your own account at your own risk)
39. `chore: license and contributing guide`
40. `ci: lint and tests on GitHub Actions` (fixture-based tests only; no device in CI)
41. `chore: tag v0.1.0`

---

### Out of scope for these milestones (from the PRD)
Messaging matches, scheduling dates, Likes You / Standouts, iOS, a standalone runner with its own API key, any hosted UI.
