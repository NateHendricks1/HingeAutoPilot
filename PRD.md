# HingeAutoPilot: Lightweight PRD

_Draft v0.2, Jan 1, 2027. Owner: Nate Hendricks._

## 1. Summary
HingeAutoPilot lets an AI agent run Nate's Hinge discover feed on its own. An MCP server drives the Hinge app on an Android emulator and turns each profile into clean data (photos + prompts + details). An agent chat such as Claude Desktop or Cursor reads that data, judges the profile against Nate's written preferences, and either skips or sends a like with an AI-written comment. Nate reviews a log afterwards.

Built for Nate first, then open-sourced for others to run on their own accounts.

## 2. Goals
- Spend every daily like on a profile Nate would actually have liked.
- Every like carries a specific, non-generic comment in Nate's voice.
- Zero manual swiping: Nate starts a session from an agent chat and walks away.
- A readable log of every decision so Nate can audit and tune `preferences.md`.

## 3. Non-goals (v1)
- Messaging matches, scheduling dates, or anything after a match.
- The "Likes You" / Standouts tabs, roses, or any paid features.
- iOS, real phones, or cloud devices (the design should not block them later).
- A standalone runner with its own model API key (possible v2).
- Any web UI or hosted service.

## 4. Decisions so far
| Topic | Decision |
|---|---|
| Audience | Nate first, then open source |
| Device | Android emulator (Android Studio AVD with Google Play) on Nate's Windows PC |
| Autonomy | Fully automatic; Nate reviews the log after |
| Comments | Playful AI-written comment on every like, except dry profiles (see below) |
| Photos | Judge only the first photo, to keep it lightweight |
| Leftover likes | Never spend leftover likes on "maybe" profiles; unused likes stay unused |
| Dry profiles | Too little to go on means skip, or at most a like with no comment |
| Orchestrator | An MCP-capable agent chat (Claude Desktop, Cursor) |
| Hinge plan | Free, so only a small number of likes per day |
| Taste | Lives in `preferences.md`, written last |

Implication of the free plan: likes are scarce and skips are cheap, so the agent should be picky and default to skip when unsure.

## 5. How it works
1. Nate opens an agent chat with the HingeAutoPilot MCP server connected and says something like "run my Hinge".
2. The agent calls `status` to confirm the emulator is on the discover feed and how many likes remain.
3. Loop: `read_profile` returns the full profile plus `preferences.md`. The agent decides, then calls `like` (with a target item and comment) or `skip`, giving a short reason either way.
4. The loop stops when likes run out, the feed is empty, or something unexpected appears (popup, paywall, logout), which `status` reports.
5. Every decision is appended to the log.

## 6. MCP tools
| Tool | Input | Output / effect |
|---|---|---|
| `status` | none | Current screen (discover, paywall, popup, logged out, unknown), likes remaining if visible, emulator connected |
| `read_profile` | none | Profile id (best effort), name, age, basics (height, location, job, etc.), prompts as question/answer pairs with item ids, the first photo as an image with its item id, plus the contents of `preferences.md` |
| `like` | `item_id`, optional `comment`, `reason` | Taps like on that specific photo or prompt, types the comment if given, sends; logs it |
| `skip` | `reason` | Taps the X; logs it |
| `dismiss_popup` | none | Closes known interstitials so the loop can continue |

Notes:
- Hinge likes a specific photo or prompt, so `read_profile` must give each item a stable id that `like` can target.
- Text comes from the Android UI tree where possible; the first photo is a cropped screenshot. The server still scrolls the profile to collect every prompt.
- The server makes no decisions. All judgment is the agent's.

## 7. Decision log
Append-only JSONL plus a readable Markdown daily summary in `logs/`. Each entry: timestamp, profile name/age, prompts, photo thumbnails (local paths), decision, liked item, comment, reason. Local only, gitignored.

## 8. Tech stack (proposed)
- Python MCP server (official MCP SDK) running natively on Windows, next to the emulator.
- `uiautomator2` / ADB for screen reading and taps.
- Android Studio emulator with a Google Play system image so Hinge installs from the Play Store.
- Humanlike pacing: randomized delays between actions and a per-session cap.

## 9. Risks
- **Account ban.** Automation breaks Hinge's terms and they do ban for it. Mitigations: slow human pacing, low daily volume (the free cap helps), no private-API calls. Nate accepts this risk for his own account; the open-source README must say so clearly.
- **Hinge refuses to run on an emulator** (device integrity checks). Milestone 0 tests this first. Fallback is a cheap Android phone over ADB, which needs no code changes.
- **UI changes** in Hinge updates break selectors. Keep selectors in one file and lean on screenshots + vision where the UI tree is unreliable.
- **Bad comments going out under Nate's name.** Mitigation: comment rules in `preferences.md`, the log review, and a dry-run mode that decides but doesn't tap.

## 10. Milestones
0. **Spike:** emulator + Hinge installed and logged in, confirm the app runs and the UI tree is readable.
1. `status` and `read_profile` working: first photo capture plus scrolling to collect all prompts.
2. `skip`, then `like` with comment, behind a `--dry-run` flag.
3. Decision log and daily summary.
4. `preferences.md` written with Nate; first real supervised session.
5. Open-source polish: README, setup guide, disclaimer, example preferences.

## 11. Success criteria (v1)
- A full session runs start to finish from one chat prompt with no manual taps.
- Across the first week, Nate agrees with at least 80% of the like/skip calls in the log.
- No comment Nate would be embarrassed by.

## 12. Resolved questions
- Leftover likes: never used on borderline profiles.
- Dry profiles: skip, or like without a comment.
- Photos: only the first photo is judged.
- Comment style: playful.
- Repo name: keep "HingeAutoPilot".
