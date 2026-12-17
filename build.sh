#!/bin/sh
# Build gecko-mail.mcpb for Claude Desktop (Settings → Extensions, or just open the file).
set -e
cd "$(dirname "$0")"
rm -f gecko-mail.mcpb
zip -qr gecko-mail.mcpb manifest.json run.py pyproject.toml uv.lock LICENSE icon.png gecko_mail -x '*__pycache__*'
echo gecko-mail.mcpb
