"""Second line of defence: what this process is allowed to do at all."""

import re
import sys

_STRING = re.compile(r'"(?:\\.|[^"\\\n])*"')
_COMMENT = re.compile(r"--[^\n]*")
_FORBIDDEN = re.compile(
    r"\bsend\b|\bkeystroke\b|\bkey\s+code\b|\bdo\s+shell\s+script\b|\brun\s+script\b|"
    r"\bload\s+script\b|\bopen\s+location\b|\bempty\s+trash\b|\buse\s+framework\b|\bSystem Events\b",
    re.IGNORECASE,
)


def check_script(script):
    """Refuse AppleScript that could send, press keys or run other programs."""
    code = _COMMENT.sub("", _STRING.sub('""', script))
    found = _FORBIDDEN.search(code)
    if found:
        raise PermissionError(f"Blocked AppleScript command: {found.group(0).strip()}")


def install():
    """No network and no child processes except osascript."""

    def hook(event, args):
        if event.startswith("socket.") or event in ("os.system", "os.exec", "os.spawn"):
            raise PermissionError(f"Blocked: {event}")
        if event == "subprocess.Popen" and list(args[1]) != ["osascript", "-"]:
            raise PermissionError("Blocked: only osascript may be started")

    sys.addaudithook(hook)
