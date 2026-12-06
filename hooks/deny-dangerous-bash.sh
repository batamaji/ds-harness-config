#!/usr/bin/env bash
# PreToolUse guard for bash: the destructive commands Claude Code blocked with
# `permissions.deny` rules. Escape hatches are named so the agent can adapt
# instead of retrying.
#
# Exit 0 allows the call. Exit 2 blocks it and feeds stderr back as the reason.
set -euo pipefail

input=$(cat)
cmd=$(printf '%s' "${input}" | jq -r '.tool_input.command // empty')

[[ -z "${cmd}" ]] && exit 0

block() {
  printf 'BLOCKED: %s\n' "$1" >&2
  exit 2
}

# A command boundary: start of line, or after ; && || | and optional spaces.
boundary='(^|;[[:space:]]*|&&[[:space:]]*|\|\|[[:space:]]*|\|[[:space:]]*)'

# Privilege escalation and raw device writes.
printf '%s' "${cmd}" | grep -qE "${boundary}(sudo|su)[[:space:]]" &&
  block 'privilege escalation is denied. Ask the user to run this themselves.'

printf '%s' "${cmd}" | grep -qE "${boundary}(mkfs|fdisk|parted|dd)[[:space:]]" &&
  block 'raw disk or filesystem operations are denied. Ask the user to run this themselves.'

# History rewriting and forced pushes.
printf '%s' "${cmd}" | grep -qE 'git[[:space:]]+push[^;&|]*--force(-with-lease)?' &&
  block 'force-push is denied. Push a new commit, or ask the user to force-push.'

printf '%s' "${cmd}" | grep -qE 'git[[:space:]]+push[^;&|]*[[:space:]]-[a-zA-Z]*f' &&
  block 'force-push is denied. Push a new commit, or ask the user to force-push.'

printf '%s' "${cmd}" | grep -qE 'git[[:space:]]+reset[[:space:]]+[^;&|]*--hard' &&
  block 'git reset --hard discards work irreversibly. Use git stash or a new branch instead.'

# Pipe-to-shell installers.
printf '%s' "${cmd}" | grep -qE '(wget|curl)[^;&|]*\|[[:space:]]*(ba|z|da)?sh' &&
  block 'piping a download into a shell is denied. Download the file, read it, then run it.'

exit 0
