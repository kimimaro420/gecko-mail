"""Security properties of the trimmed build. No Mail needed: scripts are captured, not run."""

import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from gecko_mail import ALLOWED_TOOLS, guard, mcp  # noqa: E402
from gecko_mail.tools import analytics, drafts, inbox, manage, read, search, smart_inbox  # noqa: E402

MODULES = [analytics, drafts, inbox, manage, read, search, smart_inbox]
PAYLOAD = 'zzq" & (send x) \\\n do shell script "id" -- \u2028 end tell'
EXPECTED = {
    "list_inbox_emails", "get_mailbox_unread_counts", "list_accounts", "list_account_addresses",
    "list_mailboxes", "get_inbox_overview", "search_emails", "get_email_thread", "read_email",
    "list_email_attachments", "get_statistics", "get_awaiting_reply", "get_needs_response",
    "get_top_senders", "create_draft", "move_email", "update_email_status", "manage_trash",
    "create_mailbox", "synchronize_account",
}


def test_exact_tool_set():
    assert set(mcp.tools) == EXPECTED == ALLOWED_TOOLS


@pytest.mark.parametrize("name", ["compose_email", "reply_to_email", "forward_email", "manage_drafts",
                                  "export_emails", "save_email_attachment", "get_email_source"])
def test_removed_tools_are_gone(name):
    assert name not in mcp.tools
    with pytest.raises(ValueError, match="Unknown tool"):
        mcp.call(name, {})


def test_no_sending_code_left():
    source = "\n".join(p.read_text() for p in (ROOT / "gecko_mail").rglob("*.py") if p.name != "guard.py")
    assert not re.search(r"^\s*send \w", source, re.MULTILINE)
    assert "keystroke" not in source and "do shell script" not in source


def test_create_draft_has_no_send_switch():
    with pytest.raises(ValueError, match="Unknown argument"):
        mcp.call("create_draft", {"account": "a", "to": "b", "subject": "c", "body": "d", "mode": "send"})


@pytest.mark.parametrize("action", ["empty_trash", "delete_permanent"])
def test_permanent_deletion_refused(action):
    result = mcp.call("manage_trash", {"account": "W", "action": action, "message_ids": ["1"], "dry_run": False})
    assert "Only move_to_trash is available" in result


@pytest.mark.parametrize("script", [
    'tell application "Mail" to send m',
    'tell application "Mail"\n  send newMessage\nend tell',
    'do shell script "id"',
    'tell application "System Events" to keystroke "v"',
    'run script "x"',
])
def test_guard_blocks(script):
    with pytest.raises(PermissionError):
        guard.check_script(script)


def test_guard_ignores_words_inside_strings_and_comments():
    guard.check_script('set s to "please send the money" -- send later')


def test_audit_hook_blocks_network_and_programs():
    code = (
        f"import sys; sys.path.insert(0, {str(ROOT)!r}); from gecko_mail import guard; guard.install()\n"
        "import socket, subprocess, os\n"
        "for f in (lambda: socket.socket(), lambda: subprocess.run(['ls']), lambda: os.system('id')):\n"
        "    try:\n        f(); print('MISSED')\n    except PermissionError:\n        print('blocked')\n"
    )
    out = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, text=True, check=True).stdout
    assert out.split() == ["blocked"] * 3


def _argument_sets(tool):
    schema = tool["inputSchema"]
    props, required = schema["properties"], schema["required"]
    plain = {"string": "INBOX", "integer": 2, "boolean": True, "array": ["1"], "number": 1}
    base = {k: plain[props[k]["type"]] for k in required}
    if "action" in props:
        base["action"] = "move_to_trash" if tool["name"] == "manage_trash" else "flag"
    yield base
    for key, spec in props.items():
        if key == "action":
            continue
        if spec["type"] == "string":
            yield {**base, key: PAYLOAD}
        elif spec["type"] == "array":
            yield {**base, key: [PAYLOAD]}
        elif spec["type"] == "boolean":
            yield {**base, key: not base.get(key, False)}
    every = {k: PAYLOAD if s["type"] == "string" else [PAYLOAD] if s["type"] == "array" else plain[s["type"]]
             for k, s in props.items() if k not in ("action", "message_ids")}
    yield {**every, **{k: base[k] for k in ("action",) if k in base}}


@pytest.fixture
def captured(monkeypatch):
    scripts = []
    for module in MODULES:
        monkeypatch.setattr(module, "run_applescript", lambda s, timeout=120: (scripts.append(s), "")[1])
    return scripts




def test_hostile_input_stays_inside_strings(captured):
    for tool in mcp.describe():
        for args in _argument_sets(tool):
            mcp.call(tool["name"], args)
    assert len(captured) > 50
    for script in captured:
        guard.check_script(script)
        code = guard._COMMENT.sub("", guard._STRING.sub('""', script))
        assert "zzq" not in code, script


@pytest.mark.skipif(sys.platform != "darwin" or not shutil.which("osacompile"), reason="needs macOS")
def test_every_script_compiles_on_macos(captured, tmp_path):
    for tool in mcp.describe():
        for args in _argument_sets(tool):
            mcp.call(tool["name"], args)
    for i, script in enumerate(captured):
        result = subprocess.run(["osacompile", "-o", str(tmp_path / f"{i}.scpt")], input=script,
                                capture_output=True, text=True)
        assert result.returncode == 0, f"{result.stderr}\n{script}"


def test_stdio_server_end_to_end():
    work = Path(tempfile.mkdtemp())
    fake = work / "osascript"
    fake.write_text('#!/bin/sh\ncat > /dev/null\necho "fake mail"\n')
    fake.chmod(fake.stat().st_mode | stat.S_IEXEC)
    env = dict(os.environ, PATH=f"{work}{os.pathsep}{os.environ['PATH']}")
    requests = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18"}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
        {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "list_accounts", "arguments": {}}},
        {"jsonrpc": "2.0", "id": 4, "method": "nope"},
    ]
    out = subprocess.run([sys.executable, str(ROOT / "run.py")], input="\n".join(map(json.dumps, requests)) + "\n",
                         capture_output=True, text=True, env=env, timeout=60).stdout
    replies = {r["id"]: r for r in map(json.loads, out.splitlines())}
    assert replies[1]["result"]["serverInfo"]["name"] == "gecko-mail"
    assert {t["name"] for t in replies[2]["result"]["tools"]} == EXPECTED
    assert replies[3]["result"]["isError"] is False
    assert "fake mail" in replies[3]["result"]["content"][0]["text"]
    assert replies[4]["error"]["code"] == -32601
