#!/usr/bin/env bash
# Install the DeepSeek Harness twin of trailofbits/claude-code-config.
#
# This script only owns the user-level files: it symlinks the harness home at
# ~/.dsh to this repository, so edits here are live and nothing is duplicated.
# The runtime layer (MCP servers, hooks bridge, telemetry) is a bundle and is
# installed separately with plugin_manager — see README.md.
set -euo pipefail

REPO_DIR=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
DSH_HOME=${DSH_HOME:-${HOME}/.dsh}

usage() {
  cat <<'EOF'
usage: install.sh [--uninstall] [--check]

  (no args)     symlink AGENTS.md, skills, and hooks into $DSH_HOME
  --check       verify the links point where they should, print status
  --uninstall   remove the symlinks this script created (leaves the bundle)
EOF
}

link_one() {
  local target=$1 link=$2
  if [[ -L ${link} ]]; then
    rm -f -- "${link}"
  elif [[ -e ${link} ]]; then
    printf 'refusing to replace existing non-symlink: %s\n' "${link}" >&2
    printf 'move it aside and re-run\n' >&2
    exit 1
  fi
  ln -s -- "${target}" "${link}"
  printf 'linked  %s -> %s\n' "${link}" "${target}"
}

check_one() {
  local target=$1 link=$2
  if [[ -L ${link} && $(readlink -f -- "${link}") == "${target}" ]]; then
    printf 'ok      %s -> %s\n' "${link}" "${target}"
    return 0
  fi
  printf 'MISSING %s (expected -> %s)\n' "${link}" "${target}"
  return 1
}

case ${1:-} in
-h | --help)
  usage
  exit 0
  ;;
--uninstall)
  for link in "${DSH_HOME}/AGENTS.md" "${DSH_HOME}/skills" "${DSH_HOME}/hooks"; do
    [[ -L ${link} ]] && rm -f -- "${link}" && printf 'removed %s\n' "${link}"
  done
  printf 'The bundle is still installed; remove it with plugin_manager if you want it gone.\n'
  exit 0
  ;;
--check)
  status=0
  check_one "${REPO_DIR}/global/AGENTS.md" "${DSH_HOME}/AGENTS.md" || status=1
  check_one "${REPO_DIR}/skills" "${DSH_HOME}/skills" || status=1
  check_one "${REPO_DIR}/hooks" "${DSH_HOME}/hooks" || status=1
  exit ${status}
  ;;
'') ;;
*)
  usage
  exit 2
  ;;
esac

mkdir -p -- "${DSH_HOME}"
chmod +x -- "${REPO_DIR}"/hooks/*.sh

link_one "${REPO_DIR}/global/AGENTS.md" "${DSH_HOME}/AGENTS.md"
link_one "${REPO_DIR}/skills" "${DSH_HOME}/skills"
link_one "${REPO_DIR}/hooks" "${DSH_HOME}/hooks"

# Validate what the hooks bridge will parse, so a typo fails here and not at boot.
if command -v jq >/dev/null 2>&1; then
  jq -e . "${REPO_DIR}/hooks/claude-code-hooks.json" >/dev/null
  printf 'valid   hooks/claude-code-hooks.json\n'
else
  printf 'warning: jq not found; hooks cannot run without it\n' >&2
fi

cat <<EOF

User-level files installed.

Next, install the runtime bundle once (from a DSH session, not this shell):
  plugin_manager action=install_bundle target=${REPO_DIR}/bundle-tob

Then export the Exa key wherever the harness is launched, so the MCP row can
pick it up on next boot:
  export EXA_API_KEY=...        # already present in ~/.mcp.json if you want it

Verify with: ${REPO_DIR}/install.sh --check
EOF
