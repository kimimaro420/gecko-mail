"""Entry point: install the guard, then serve MCP over stdio."""

import os
import threading
import time

from gecko_mail import guard


def _start_orphan_watcher(interval_sec: int = 10, get_ppid=os.getppid, exit_fn=os._exit) -> None:
    """Exit when Claude goes away: a leftover server would keep relaunching Mail."""
    initial_ppid = get_ppid()

    def _watch() -> None:
        while True:
            if get_ppid() != initial_ppid:
                exit_fn(0)
                return
            time.sleep(interval_sec)

    threading.Thread(target=_watch, daemon=True).start()


def main():
    guard.install()
    _start_orphan_watcher()
    from gecko_mail import mcp

    mcp.run()


if __name__ == "__main__":
    main()
