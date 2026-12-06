#!/usr/bin/env bash
# PreToolUse guard: block npm in a project that uses pnpm.
#
# Ported from trailofbits/claude-code-config hooks/enforce-package-manager.sh,
# generalized to also catch pnpm-workspace.yaml and the common npm subcommands.
# Only fires when the project actually declares pnpm, so it never gets in the way
# of an npm-only repository.
#
# Exit 0 allows the call. Exit 2 blocks it and feeds stderr back as the reason.
set -euo pipefail

input=$(cat)
cmd=$(printf '%s' "${input}" | jq -r '.tool_input.command // empty')

[[ -z ${cmd} ]] && exit 0

project=${CLAUDE_PROJECT_DIR:-${PWD}}
if [[ ! -f ${project}/pnpm-lock.yaml && ! -f ${project}/pnpm-workspace.yaml ]]; then
  exit 0
fi

if printf '%s' "${cmd}" | grep -qE '(^|[;&|][[:space:]]*)npm[[:space:]]+(install|i|ci|add|remove|rm|uninstall|run|exec|test|update|audit|dedupe|prune)([[:space:]]|$)'; then
  echo 'BLOCKED: this project uses pnpm, not npm. Use pnpm instead.' >&2
  exit 2
fi

exit 0
