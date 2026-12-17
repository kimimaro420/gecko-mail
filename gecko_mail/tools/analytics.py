"""Analytics tools: attachments, statistics, exports, and dashboard."""

from typing import Optional, List, Dict, Any

from gecko_mail.annotations import read_only
from gecko_mail.server import mcp
from gecko_mail.core import inject_preferences, escape_applescript, run_applescript, inbox_mailbox_script, build_mailbox_ref
from gecko_mail.constants import SKIP_FOLDERS


@mcp.tool(annotations=read_only("List Email Attachments"))
@inject_preferences
def list_email_attachments(
    account: str,
    subject_keyword: str = "",
    max_results: int = 1,
    message_id: Optional[str] = None,
    mailbox: str = "INBOX"
) -> str:
    """
    List attachments for emails matching a subject keyword.

    Args:
        account: Account name (e.g., "Gmail", "Work", "Personal")
        subject_keyword: Keyword to search for in email subjects
        max_results: Maximum number of matching emails to check (default: 1)
        message_id: Numeric internal Mail id; overrides subject_keyword
        mailbox: Mailbox for id lookup (default: "INBOX"); nested names use "/"

    Returns:
        List of attachments with their names and sizes
    """

    if message_id is not None:
        message_id = str(message_id).strip()
        if not message_id or not message_id.isascii() or not message_id.isdigit():
            return "Error: message_id must contain digits only"
        escaped_account = escape_applescript(account)
        escaped_mailbox = escape_applescript(mailbox)
        script = f'''
        tell application "Mail"
            try
                set targetAccount to account "{escaped_account}"
                {build_mailbox_ref(mailbox, account_var="targetAccount")}
                set targetMessage to «class mssg» id {message_id} of targetMailbox
                set messageSubject to subject of targetMessage
            on error
                return "Error: message {message_id} not found in mailbox {escaped_mailbox} of account {escaped_account}"
            end try
            try
                set outputText to "ATTACHMENTS FOR: " & messageSubject & return & return
                set outputText to outputText & "✉ " & messageSubject & return
                set outputText to outputText & "   From: " & sender of targetMessage & return
                set outputText to outputText & "   Date: " & (date received of targetMessage as string) & return & return
                set msgAttachments to mail attachments of targetMessage
                set attachmentCount to count of msgAttachments
                if attachmentCount > 0 then
                    set outputText to outputText & "   Attachments (" & attachmentCount & "):" & return
                    repeat with anAttachment in msgAttachments
                        set attachmentName to ""
                        try
                            set attachmentName to name of anAttachment
                        end try
                        set attachmentSize to ""
                        try
                            set attachmentSize to file size of anAttachment
                        end try
                        try
                            set sizeInKB to (attachmentSize / 1024) as integer
                            set outputText to outputText & "   📎 " & attachmentName & " (" & sizeInKB & " KB)" & return
                        on error
                            set outputText to outputText & "   📎 " & attachmentName & return
                        end try
                    end repeat
                else
                    set outputText to outputText & "   No attachments" & return
                end if
                set outputText to outputText & return
                set outputText to outputText & "========================================" & return
                set outputText to outputText & "FOUND: 1 matching email(s)" & return
                set outputText to outputText & "========================================" & return
                return outputText
            on error errMsg
                return "Error: " & errMsg
            end try
        end tell
        '''
        return run_applescript(script)
    if not subject_keyword:
        return "Error: subject_keyword or message_id is required"

    # Escape for AppleScript
    escaped_keyword = escape_applescript(subject_keyword)
    escaped_account = escape_applescript(account)

    script = f'''
    tell application "Mail"
        set outputText to "ATTACHMENTS FOR: {escaped_keyword}" & return & return
        set resultCount to 0

        try
            set targetAccount to account "{escaped_account}"
            {inbox_mailbox_script("inboxMailbox", "targetAccount")}
            set inboxMessages to every message of inboxMailbox

            repeat with aMessage in inboxMessages
                if resultCount >= {max_results} then exit repeat

                try
                    set messageSubject to subject of aMessage

                    -- Check if subject contains keyword
                    if messageSubject contains "{escaped_keyword}" then
                        set messageSender to sender of aMessage
                        set messageDate to date received of aMessage

                        set outputText to outputText & "✉ " & messageSubject & return
                        set outputText to outputText & "   From: " & messageSender & return
                        set outputText to outputText & "   Date: " & (messageDate as string) & return & return

                        -- Get attachments
                        set msgAttachments to mail attachments of aMessage
                        set attachmentCount to count of msgAttachments

                        if attachmentCount > 0 then
                            set outputText to outputText & "   Attachments (" & attachmentCount & "):" & return

                            repeat with anAttachment in msgAttachments
                                set attachmentName to name of anAttachment
                                try
                                    set attachmentSize to size of anAttachment
                                    set sizeInKB to (attachmentSize / 1024) as integer
                                    set outputText to outputText & "   📎 " & attachmentName & " (" & sizeInKB & " KB)" & return
                                on error
                                    set outputText to outputText & "   📎 " & attachmentName & return
                                end try
                            end repeat
                        else
                            set outputText to outputText & "   No attachments" & return
                        end if

                        set outputText to outputText & return
                        set resultCount to resultCount + 1
                    end if
                end try
            end repeat

            set outputText to outputText & "========================================" & return
            set outputText to outputText & "FOUND: " & resultCount & " matching email(s)" & return
            set outputText to outputText & "========================================" & return

        on error errMsg
            return "Error: " & errMsg
        end try

        return outputText
    end tell
    '''

    result = run_applescript(script)
    return result


@mcp.tool(annotations=read_only("Get Email Statistics"))
@inject_preferences
def get_statistics(
    account: str,
    scope: str = "account_overview",
    sender: Optional[str] = None,
    mailbox: Optional[str] = None,
    days_back: int = 30
) -> str:
    """
    Get comprehensive email statistics and analytics.

    Args:
        account: Account name (e.g., "Gmail", "Work")
        scope: Analysis scope: "account_overview", "sender_stats", "mailbox_breakdown"
        sender: Specific sender for "sender_stats" scope
        mailbox: Specific mailbox for "mailbox_breakdown" scope
        days_back: Number of days to analyze (default: 30, 0 = all time)

    Returns:
        Formatted statistics report with metrics and insights
    """

    # Escape user inputs for AppleScript
    escaped_account = escape_applescript(account)
    escaped_sender = escape_applescript(sender) if sender else None
    escaped_mailbox = escape_applescript(mailbox) if mailbox else None

    # Calculate date threshold if days_back > 0
    date_filter = ""
    if days_back > 0:
        date_filter = f'''
            set targetDate to (current date) - ({days_back} * days)
        '''

    # Build skip folders condition from constants
    skip_folder_checks = ' and '.join(
        f'mailboxName is not "{f}"' for f in SKIP_FOLDERS
    )

    if scope == "account_overview":
        script = f'''
        tell application "Mail"
            set outputText to "╔══════════════════════════════════════════╗" & return
            set outputText to outputText & "║      EMAIL STATISTICS - {escaped_account}       ║" & return
            set outputText to outputText & "╚══════════════════════════════════════════╝" & return & return

            {date_filter}

            try
                set targetAccount to account "{escaped_account}"
                set allMailboxes to every mailbox of targetAccount

                -- Initialize counters
                set totalEmails to 0
                set totalUnread to 0
                set totalRead to 0
                set totalFlagged to 0
                set totalWithAttachments to 0
                set senderCounts to {{}}
                set mailboxCounts to {{}}

                -- Analyze all mailboxes
                repeat with aMailbox in allMailboxes
                    try
                        set mailboxName to name of aMailbox

                        -- Skip system folders
                        if {skip_folder_checks} then

                            -- Use whose clause for date pre-filtering when days_back > 0
                            if {days_back} > 0 then
                                set mailboxMessages to (every message of aMailbox whose date received > targetDate)
                            else
                                set mailboxMessages to every message of aMailbox
                            end if
                            set mailboxTotal to 0

                            repeat with aMessage in mailboxMessages
                                try
                                    set totalEmails to totalEmails + 1
                                    set mailboxTotal to mailboxTotal + 1

                                    -- Count read/unread
                                    if read status of aMessage then
                                        set totalRead to totalRead + 1
                                    else
                                        set totalUnread to totalUnread + 1
                                    end if

                                    -- Count flagged
                                    try
                                        if flagged status of aMessage then
                                            set totalFlagged to totalFlagged + 1
                                        end if
                                    end try

                                    -- Count attachments
                                    set attachmentCount to count of mail attachments of aMessage
                                    if attachmentCount > 0 then
                                        set totalWithAttachments to totalWithAttachments + 1
                                    end if

                                    -- Track senders (top 10)
                                    set messageSender to sender of aMessage
                                    set senderFound to false
                                    repeat with senderPair in senderCounts
                                        if item 1 of senderPair is messageSender then
                                            set item 2 of senderPair to (item 2 of senderPair) + 1
                                            set senderFound to true
                                            exit repeat
                                        end if
                                    end repeat
                                    if not senderFound then
                                        set end of senderCounts to {{messageSender, 1}}
                                    end if
                                end try
                            end repeat

                            -- Store mailbox counts
                            if mailboxTotal > 0 then
                                set end of mailboxCounts to {{mailboxName, mailboxTotal}}
                            end if

                        end if
                    on error
                        -- Skip mailboxes that throw errors (smart mailboxes, etc.)
                    end try
                end repeat

                -- Format output
                set outputText to outputText & "📊 VOLUME METRICS" & return
                set outputText to outputText & "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" & return
                set outputText to outputText & "Total Emails: " & totalEmails & return
                if totalEmails > 0 then
                    set outputText to outputText & "Unread: " & totalUnread & " (" & (round ((totalUnread / totalEmails) * 100)) & "%)" & return
                    set outputText to outputText & "Read: " & totalRead & " (" & (round ((totalRead / totalEmails) * 100)) & "%)" & return
                    set outputText to outputText & "Flagged: " & totalFlagged & return
                    set outputText to outputText & "With Attachments: " & totalWithAttachments & " (" & (round ((totalWithAttachments / totalEmails) * 100)) & "%)" & return
                else
                    set outputText to outputText & "Unread: 0" & return
                    set outputText to outputText & "Read: 0" & return
                    set outputText to outputText & "Flagged: 0" & return
                    set outputText to outputText & "With Attachments: 0" & return
                end if
                set outputText to outputText & return

                -- Top senders (show top 5)
                set outputText to outputText & "👥 TOP SENDERS" & return
                set outputText to outputText & "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" & return
                set topCount to 0
                repeat with senderPair in senderCounts
                    set topCount to topCount + 1
                    if topCount > 5 then exit repeat
                    set outputText to outputText & item 1 of senderPair & ": " & item 2 of senderPair & " emails" & return
                end repeat
                set outputText to outputText & return

                -- Mailbox distribution (show top 5)
                set outputText to outputText & "📁 MAILBOX DISTRIBUTION" & return
                set outputText to outputText & "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" & return
                set topCount to 0
                repeat with mailboxPair in mailboxCounts
                    set topCount to topCount + 1
                    if topCount > 5 then exit repeat
                    if totalEmails > 0 then
                        set mailboxPercent to round ((item 2 of mailboxPair / totalEmails) * 100)
                        set outputText to outputText & item 1 of mailboxPair & ": " & item 2 of mailboxPair & " (" & mailboxPercent & "%)" & return
                    else
                        set outputText to outputText & item 1 of mailboxPair & ": " & item 2 of mailboxPair & return
                    end if
                end repeat

            on error errMsg
                return "Error: " & errMsg
            end try

            return outputText
        end tell
        '''

    elif scope == "sender_stats":
        if not sender:
            return "Error: 'sender' parameter required for sender_stats scope"

        # Build whose clause for fast app-level filtering
        whose_parts = [f'sender contains "{escaped_sender}"']
        if days_back > 0:
            whose_parts.append('date received > targetDate')
        whose_clause = ' and '.join(whose_parts)

        script = f'''
        tell application "Mail"
            set outputText to "SENDER STATISTICS" & return & return
            set outputText to outputText & "Sender: {escaped_sender}" & return
            set outputText to outputText & "Account: {escaped_account}" & return & return

            {date_filter}

            try
                set targetAccount to account "{escaped_account}"
                set allMailboxes to every mailbox of targetAccount

                set totalFromSender to 0
                set unreadFromSender to 0
                set withAttachments to 0

                repeat with aMailbox in allMailboxes
                    try
                        set mailboxName to name of aMailbox

                        -- Skip system folders
                        if {skip_folder_checks} then

                            -- Use whose clause for fast app-level filtering
                            set matchedMessages to (every message of aMailbox whose {whose_clause})

                            repeat with aMessage in matchedMessages
                                try
                                    set totalFromSender to totalFromSender + 1

                                    if not (read status of aMessage) then
                                        set unreadFromSender to unreadFromSender + 1
                                    end if

                                    if (count of mail attachments of aMessage) > 0 then
                                        set withAttachments to withAttachments + 1
                                    end if
                                end try
                            end repeat

                        end if
                    on error
                        -- Skip mailboxes that throw errors (smart mailboxes, etc.)
                    end try
                end repeat

                set outputText to outputText & "Total emails: " & totalFromSender & return
                set outputText to outputText & "Unread: " & unreadFromSender & return
                set outputText to outputText & "With attachments: " & withAttachments & return

            on error errMsg
                return "Error: " & errMsg
            end try

            return outputText
        end tell
        '''

    elif scope == "mailbox_breakdown":
        mailbox_param = escaped_mailbox if mailbox else "INBOX"

        script = f'''
        tell application "Mail"
            set outputText to "MAILBOX STATISTICS" & return & return
            set outputText to outputText & "Mailbox: {mailbox_param}" & return
            set outputText to outputText & "Account: {escaped_account}" & return & return

            try
                set targetAccount to account "{escaped_account}"
                try
                    set targetMailbox to mailbox "{mailbox_param}" of targetAccount
                on error
                    if "{mailbox_param}" is "INBOX" then
                        set targetMailbox to mailbox "Inbox" of targetAccount
                    else
                        error "Mailbox not found"
                    end if
                end try

                set mailboxMessages to every message of targetMailbox
                set totalMessages to count of mailboxMessages
                set unreadMessages to unread count of targetMailbox

                set outputText to outputText & "Total messages: " & totalMessages & return
                set outputText to outputText & "Unread: " & unreadMessages & return
                set outputText to outputText & "Read: " & (totalMessages - unreadMessages) & return

            on error errMsg
                return "Error: " & errMsg
            end try

            return outputText
        end tell
        '''

    else:
        return f"Error: Invalid scope '{scope}'. Use: account_overview, sender_stats, mailbox_breakdown"

    result = run_applescript(script)
    return result




def _get_recent_emails_structured(
    max_total: int = 20,
    max_per_account: int = 10
) -> List[Dict[str, Any]]:
    """
    Internal helper to get recent emails from all accounts as structured data.

    Returns list of dicts with keys:
    - subject: str
    - sender: str
    - date: str
    - is_read: bool
    - account: str
    - preview: str
    """
    script = f'''
    tell application "Mail"
        set allEmails to {{}}
        set allAccounts to every account

        repeat with anAccount in allAccounts
            set accountName to name of anAccount
            set emailCount to 0

            try
                {inbox_mailbox_script("inboxMailbox", "anAccount")}

                set inboxMessages to every message of inboxMailbox

                repeat with aMessage in inboxMessages
                    if emailCount >= {max_per_account} then exit repeat

                    try
                        set messageSubject to subject of aMessage
                        set messageSender to sender of aMessage
                        set messageDate to date received of aMessage
                        set messageRead to read status of aMessage

                        -- Get preview
                        set messagePreview to ""
                        try
                            set msgContent to content of aMessage
                            if length of msgContent > 150 then
                                set messagePreview to text 1 thru 150 of msgContent
                            else
                                set messagePreview to msgContent
                            end if
                            -- Clean up preview
                            set AppleScript's text item delimiters to {{return, linefeed}}
                            set contentParts to text items of messagePreview
                            set AppleScript's text item delimiters to " "
                            set messagePreview to contentParts as string
                            set AppleScript's text item delimiters to ""
                        end try

                        -- Format as parseable string: SUBJECT|||SENDER|||DATE|||READ|||ACCOUNT|||PREVIEW
                        set emailRecord to messageSubject & "|||" & messageSender & "|||" & (messageDate as string) & "|||" & messageRead & "|||" & accountName & "|||" & messagePreview
                        set end of allEmails to emailRecord
                        set emailCount to emailCount + 1
                    end try
                end repeat
            end try
        end repeat

        -- Join all emails with newline
        set AppleScript's text item delimiters to linefeed
        set emailOutput to allEmails as string
        set AppleScript's text item delimiters to ""
        return emailOutput
    end tell
    '''

    result = run_applescript(script)

    # Parse the result into structured data
    emails = []
    if result:
        for line in result.split('\n'):
            if '|||' in line:
                # Use maxsplit=5 so preview field (last) can contain '|||'
                parts = line.split('|||', 5)
                if len(parts) >= 5:
                    emails.append({
                        'subject': parts[0].strip(),
                        'sender': parts[1].strip(),
                        'date': parts[2].strip(),
                        'is_read': parts[3].strip().lower() == 'true',
                        'account': parts[4].strip(),
                        'preview': parts[5].strip() if len(parts) > 5 else ''
                    })

    # Emails arrive in inbox order (newest first per account)
    # Limit to max_total
    return emails[:max_total]


