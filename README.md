<img src="icon.png" width="96" alt="">

# gecko-mail

[![tests](https://github.com/kimimaro420/gecko-mail/actions/workflows/test.yml/badge.svg)](https://github.com/kimimaro420/gecko-mail/actions/workflows/test.yml)

Lets Claude Desktop read and tidy **Apple Mail on your Mac** — and nothing more.
No sending, no permanent deletion, no third-party dependencies.

[Русская версия](README.ru.md)

> **Status: early (0.1.0).** The test suite runs on macOS and Linux with Mail mocked out.
> It has not yet been used against a real mailbox. Treat it accordingly.

## What it can do

| | Tools |
|---|---|
| Read | `list_accounts`, `list_mailboxes`, `list_inbox_emails`, `search_emails`, `read_email`, `get_email_thread`, `get_needs_response`, `get_awaiting_reply`, `get_top_senders`, … (15) |
| Tidy | `move_email`, `update_email_status`, `manage_trash` (to Trash only), `create_mailbox` |
| Write | `create_draft` — a new plain-text draft, saved in Drafts |

## What it can't do — by design

Send, reply or forward. Erase mail or empty Trash. Read or attach files. Open links.
The code for these features is **removed**, not switched off.

## Why trust it

- **Zero dependencies.** The MCP stdio protocol is ~120 lines of standard library (`gecko_mail/server.py`). Nothing is downloaded from PyPI.
- **Allowlist of 20 tools.** Anything else is unregistered at start-up.
- **Second line of defence** (`gecko_mail/guard.py`): every AppleScript is checked for `send`, `keystroke`, `do shell script`, `System Events` and similar before it runs; a Python audit hook blocks sockets and every child process except `osascript`.
- **Hostile-input tests:** every tool is called with AppleScript-injection payloads in every string field; the suite fails if any of it escapes a string literal. On macOS CI every generated script is also compiled with `osacompile`.
- **Upstream's own tests** for the code we kept still run and pass (`tests/upstream`).

Honest limits: the guard is a blocklist, not a proof. About 5,000 lines come from upstream and were reviewed selectively. Mail content you let Claude read is sent to Anthropic, and emails can contain prompt-injection text — see [docs/instructions.md](docs/instructions.md).

## Install

1. Download `gecko-mail.mcpb` from [Releases](https://github.com/kimimaro420/gecko-mail/releases) (or run `./build.sh`).
2. Open it; Claude Desktop offers to install it.
3. Allow Claude to control Mail when macOS asks.
4. In the extension's settings keep the tidy tools on **ask every time**.
5. Try: *"Show my mailboxes and the five latest emails. Don't change anything."*

Then personalise it: [docs/setup.md](docs/setup.md). To remove: Settings → Extensions → uninstall, and revoke Mail in System Settings → Privacy & Security → Automation.

## Development

```sh
python -m pip install pytest ruff
ruff check . && python -m pytest -q
./build.sh
```

## Credits

A trimmed rewrite of [patrickfreyer/apple-mail-mcp](https://github.com/patrickfreyer/apple-mail-mcp) 3.4.0 (MIT). The git history starts from upstream commit `beb3455`, so `git diff beb3455` shows every change. Thank you, Patrick.
