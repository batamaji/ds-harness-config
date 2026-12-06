#!/usr/bin/env bash
# PreToolUse guard: reproduce the Claude Code `permissions.deny` path rules.
#
# DSH has no declarative read/deny list, so this hook supplies the equivalent
# and runs before read, write, edit, grep, glob, and bash.
#
# Exit 0 allows the call. Exit 2 blocks it and feeds stderr back as the reason.
set -euo pipefail

input=$(cat)

tool=$(printf '%s' "${input}" | jq -r '.tool_name // .tool.name // "" | ascii_downcase')

# Allowlist of path- and command-bearing fields only. File contents are
# deliberately excluded: a document that merely mentions a credential path must
# not be blocked, only an operation that targets one.
blob=$(printf '%s' "${input}" | jq -r '
  (.tool_input // .tool.input // {}) as $i
  | [$i.file_path, $i.path, $i.pattern, $i.glob, $i.command, $i.target,
     ($i.paths // [] | .[]), ($i.files // [] | .[] | .path? // empty)]
  | map(select(. != null)) | join(" ")
')

[[ -z "${blob}" ]] && exit 0

# Credentials, keys, and cloud state: never read, never written.
secret_paths='\.ssh([/"]|$)''|\.gnupg([/"]|$)''|/\.aws([/"]|$)''|/\.azure([/"]|$)''|/\.kube([/"]|$)''|/\.config/gh([/"]|$)''|\.git-credentials''|/\.docker/config\.json''|\.npmrc([/"]|$)''|\.pypirc''|\.gem/credentials''|/Library/Keychains'

# Shell startup files: reading is fine, editing is how a backdoor gets planted.
shell_rc='(^|/)\.(bashrc|zshrc|bash_profile|profile)(["/]|$)'

if printf '%s' "${blob}" | grep -qE "${secret_paths}"; then
  echo 'BLOCKED: this path holds credentials, keys, or cloud state and is on the deny list. Ask the user to run it themselves if it is genuinely required.' >&2
  exit 2
fi

case "${tool}" in
write | edit)
  if printf '%s' "${blob}" | grep -qE "${shell_rc}"; then
    echo 'BLOCKED: editing a shell startup file is denied. Ask the user to make this change themselves.' >&2
    exit 2
  fi
  ;;
esac

exit 0
