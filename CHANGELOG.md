# Changelog

## 0.1.2 — 2026-12-17

- Added the icon.

## 0.1.1 — 2026-12-17

- Fixed `create_draft` on a real Mac: Mail can't resolve `item 1 of email addresses of account`; the list is copied first.
- Verified on macOS with Mail: accounts, inbox listing, unread counts, Cyrillic subject and body search in any letter case.

## 0.1.0 — 2026-12-17

First release, forked in spirit from patrickfreyer/apple-mail-mcp 3.4.0.

- Removed: sending, replying, forwarding, draft management, rich/HTML drafts, attachments (save/attach), export, raw source, dashboard UI, permanent deletion and emptying Trash.
- Added: `create_draft` (plain text, hidden window, never sends).
- Replaced FastMCP with a ~120-line standard-library MCP stdio server. No dependencies.
- Added `guard.py`: AppleScript blocklist and a Python audit hook (no sockets, no processes except `osascript`).
- Removed the last `do shell script` (lowercasing); AppleScript text comparison is already case-insensitive.
- Tests: security suite, upstream tests for kept code, `osacompile` of every generated script on macOS CI.

Not yet verified on a real mailbox: Cyrillic/accented search after the lowercasing change, drafts in every account type, behaviour after macOS updates.
