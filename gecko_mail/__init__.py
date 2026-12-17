"""gecko-mail: a trimmed, dependency-free Apple Mail MCP server (based on patrickfreyer/apple-mail-mcp 3.4.0, MIT)."""

__version__ = "0.1.1"
UI_AVAILABLE = False

from gecko_mail.server import mcp
from gecko_mail.tools import inbox, search, manage, analytics, smart_inbox, read, drafts  # noqa: F401

ALLOWED_TOOLS = {
    "list_inbox_emails", "get_mailbox_unread_counts", "list_accounts", "list_account_addresses",
    "list_mailboxes", "get_inbox_overview", "search_emails", "get_email_thread", "read_email",
    "list_email_attachments", "get_statistics", "get_awaiting_reply", "get_needs_response",
    "get_top_senders", "create_draft", "move_email", "update_email_status", "manage_trash",
    "create_mailbox", "synchronize_account",
}
for _name in list(mcp.tools):
    if _name not in ALLOWED_TOOLS:
        del mcp.tools[_name]
