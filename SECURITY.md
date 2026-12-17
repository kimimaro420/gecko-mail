# Security

gecko-mail exists to be the boring, safe way to give an AI access to Apple Mail.
If you find a way to make it send mail, erase mail, run a program, reach the network,
or break out of an AppleScript string — that's a bug we want to hear about.

Please report it privately: **Security → Report a vulnerability** on this repository
(GitHub private advisories). Don't open a public issue for it.

## Threat model

- **In scope:** a hostile email (subject, sender, body) or a confused/injected model
  causing an action beyond reading, drafting, moving, flagging or trashing.
- **Out of scope:** what the model does with mail it was allowed to read, a compromised
  Mac or Claude Desktop, and Mail's own behaviour.
