#!/bin/sh
# Pre-registration 3: write the four guides, then ask the readers. Resumable: rerun it and it carries on.
# Uses the Claude sign-in on this machine (no API key). Run from the repository root.
set -u
export CODESTORY_PROVIDER=claude-cli ANTHROPIC_API_KEY= PYTHONPATH=src GUIDE_WITHOUT_STORY=1
export CLAUDE_BIN="${CLAUDE_BIN:-$HOME/Library/Application Support/Claude/claude-code/2.1.345/e2e7c90ab5e3/claude.app/Contents/MacOS/claude}"
for n in 0 1 2 3; do
  [ -f stories/private/wz-v$n/guide.json ] || .venv/bin/python codestory/guide.py stories/private/wz-v$n || { echo "guide for v$n did not finish"; exit 1; }
done
.venv/bin/python experiment3/readers.py prompts || exit 1
.venv/bin/python experiment3/readers.py run || exit 1
.venv/bin/python experiment3/readers.py tally
