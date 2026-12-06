#!/usr/bin/env bash
# Emit a change receipt for the current run: what changed, what is provable.
# The agent fills VERIFIED / NOT VERIFIED from tool output; this script supplies
# the deterministic half (git state) so the receipt cannot be pure narrative.
set -euo pipefail
out=${1:-receipts/receipt-$(date +%Y%m%d-%H%M%S).md}
mkdir -p "$(dirname "$out")"

{
  echo "# Change receipt — $(date -u +%Y-%m-%dT%H:%MZ)"
  echo
  echo "## Environment"
  echo "- cwd: \`$PWD\`"
  if git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
    echo "- branch: \`$(git branch --show-current)\`"
    echo "- head: \`$(git log -1 --format='%h %s' 2>/dev/null || echo 'no commits')\`"
    echo
    echo "## Changed (git)"
    echo '```'
    git status --short 2>/dev/null || true
    echo '```'
    echo
    echo "## Scale"
    echo '```'
    git diff --stat 2>/dev/null | tail -5 || true
    echo '```'
  else
    echo "- not a git repository; no change evidence available"
  fi
  echo
  echo "## Verified"
  echo "_Fill from tool output only: command, then its result._"
  echo
  echo "## Not verified"
  echo "_What was NOT checked. An empty section here is a lie._"
  echo
  echo "## Decisions"
  echo "_Choices made and why._"
  echo
  echo "## Risks / approval needed"
  echo
} >"$out"
echo "receipt: $out"
