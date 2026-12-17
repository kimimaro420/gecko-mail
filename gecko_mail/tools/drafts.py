"""Plain-text drafts only: no sending, no attachments, no windows."""

from typing import Optional

from gecko_mail.annotations import local_write
from gecko_mail.core import escape_applescript, run_applescript
from gecko_mail.server import mcp


@mcp.tool(annotations=local_write("Create Draft"))
def create_draft(account: str, to: str, subject: str, body: str, cc: Optional[str] = None) -> str:
    """
    Save a new plain-text draft in the account's Drafts. Never sends.
    To answer a message, pass its sender as `to` and "Re: <subject>" as `subject`
    (the draft is not linked into the original thread).

    Args:
        account: Account name, as returned by list_accounts
        to: Recipient addresses, comma-separated
        subject: Subject line
        body: Plain text
        cc: Optional CC addresses, comma-separated
    """
    recipients = ""
    for kind, value in (("to", to), ("cc", cc or "")):
        for address in [a.strip() for a in value.split(",") if a.strip()]:
            recipients += (
                f"make new {kind} recipient at end of {kind} recipients "
                f'with properties {{address:"{escape_applescript(address)}"}}\n'
            )
    script = f'''
tell application "Mail"
    set targetAccount to account "{escape_applescript(account)}"
    -- copy the list first: Mail refuses "item 1 of email addresses of account"
    set addressList to email addresses of targetAccount
    set senderAddress to item 1 of addressList
    set newMessage to make new outgoing message with properties {{subject:"{escape_applescript(subject)}", content:"{escape_applescript(body)}", visible:false, sender:senderAddress}}
    tell newMessage
        {recipients}
    end tell
    save newMessage
    return "Draft saved. Nothing was sent."
end tell
'''
    return run_applescript(script)
