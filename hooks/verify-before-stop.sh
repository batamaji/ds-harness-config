#!/usr/bin/env bash
# Stop gate. If the workspace defines .dsh/accept.sh, the agent may not finish
# until it exits 0. Without one, ask the three completion questions once.
#
# stop_hook_active is always false in this bridge, so the loop guard is ours:
# acceptance failures are capped at 3 attempts, then the stop is allowed with a
# warning rather than trapping the session.
set -euo pipefail
[[ ${DSH_NO_STOP_HOOK:-} == 1 ]] && exit 0

input=$(cat)
session=$(printf '%s' "${input}" | jq -r '.session_id // empty')
[[ -z ${session} ]] && exit 0

state="${DSH_HOME:-${HOME}/.dsh}/stop-hook"
mkdir -p -- "${state}"
attempts_file="${state}/${session}.accept"

if [[ -x .dsh/accept.sh ]]; then
  n=0
  [[ -f ${attempts_file} ]] && n=$(cat "${attempts_file}")
  if out=$(bash .dsh/accept.sh 2>&1); then
    rm -f -- "${attempts_file}"
    exit 0
  fi
  n=$((n + 1))
  printf '%s' "$n" >"${attempts_file}"
  if ((n >= 3)); then
    rm -f -- "${attempts_file}"
    printf 'Acceptance check failed 3 times; allowing the stop.\nReport it as unverified.\n' >&2
    exit 0
  fi
  {
    printf 'Acceptance check .dsh/accept.sh failed (attempt %d of 3):\n\n' "$n"
    printf '%s\n' "${out}" | head -40
    printf '\nFix it, or say plainly that the task is unverified.\n'
  } >&2
  exit 2
fi

marker="${state}/${session}"
[[ -e ${marker} ]] && exit 0
: >"${marker}"
cat >&2 <<'MSG'
Completion check before you stop:

1. Does every claim in your summary trace to a tool result from this session?
2. Did you defer work as "pre-existing" or "follow-up"? Do it, or say why not.
3. Did you answer the question that was asked?

If all three hold, stop again. This runs once per session.
MSG
exit 2
