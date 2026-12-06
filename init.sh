#!/usr/bin/env bash
# Startup path for this harness repository.
#
# Deterministic and offline: no model, no network. Exit 0 means the environment
# is ready to work. Run it at the start of every session, before touching files.
#
#   ./init.sh                    check and verify, do not launch anything
#   RUN_START_COMMAND=1 ./init.sh  also exec the start command (blocking)
set -euo pipefail

ROOT_DIR=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
cd "$ROOT_DIR"

VERIFY_CMD=(./verify.sh)
START_CMD=(dsh web)
ARTIFACTS=(
  global/AGENTS.md
  PROGRESS.md
  DECISIONS.md
  feature_list.json
  session-handoff.md
  clean-state-checklist.md
  .dsh/accept.sh
)

echo "==> Working directory: $PWD"

echo "==> Required artifacts"
missing=0
for f in "${ARTIFACTS[@]}"; do
  if [[ -e $f ]]; then
    printf '    ok    %s\n' "$f"
  else
    printf '    MISS  %s\n' "$f"
    missing=1
  fi
done
if ((missing)); then
  echo "init: harness artifacts missing; ./verify.sh names which check owns each one" >&2
  exit 1
fi

echo "==> Tools"
for t in git jq node dsh uvx; do
  if command -v "$t" >/dev/null 2>&1; then
    printf '    ok    %s\n' "$t"
  else
    printf '    MISS  %s\n' "$t"
  fi
done

echo "==> Where the work stands"
sed -n '1,12p' PROGRESS.md
echo
jq -r '
  .features[]
  | select(.status != "passing")
  | "    \(.id) [\(.status)] \(.title)"
' feature_list.json
echo "    passing: $(jq -r '[.features[] | select(.status == "passing")] | length' feature_list.json) of $(jq -r '.features | length' feature_list.json)"

echo "==> Recent checkpoints"
git log --oneline -5 2>/dev/null || echo "    (no commits yet)"

echo "==> Baseline verification"
"${VERIFY_CMD[@]}"

echo
echo "Start command: ${START_CMD[*]}"
echo "Set RUN_START_COMMAND=1 to launch it from here."
if [[ ${RUN_START_COMMAND:-0} == 1 ]]; then
  exec "${START_CMD[@]}"
fi
