#!/usr/bin/env bash
# Acceptance gate for this harness repository.
#
# The Stop gate (hooks/verify-before-stop.sh) runs this before a session may finish.
# Exit 0 = allowed. Keep it deterministic: files, jq, greps, the verifier. Never ask
# a model, never touch the network. Cap: the Stop gate allows the stop after 3 failures.
set -euo pipefail

ROOT=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
cd "$ROOT"

fail() {
  printf 'accept: %s\n' "$1" >&2
  exit 1
}

# 1. The harness artifacts exist and are non-empty.
for f in global/AGENTS.md PROGRESS.md DECISIONS.md feature_list.json \
  session-handoff.md clean-state-checklist.md init.sh .dsh/accept.sh; do
  [[ -s $f ]] || fail "missing or empty artifact: $f"
done

# 2. The feature list is valid and obeys its own rules.
jq -e . feature_list.json >/dev/null 2>&1 || fail "feature_list.json is not valid JSON"

active=$(jq -r '[.features[] | select(.status == "in_progress")] | length' feature_list.json)
((active <= 1)) || fail "$active features are in_progress; the rule allows at most 1"

jq -e '
  [.features[] | select(.status == "passing") | select((.evidence | length) == 0)]
  | length == 0
' feature_list.json >/dev/null ||
  fail "a passing feature has no evidence; passing requires recorded evidence"

jq -e '
  [.features[] | select(.status != "not_started") | select((.verification | length) == 0)]
  | length == 0
' feature_list.json >/dev/null ||
  fail "a started feature has no verification command"

# 3. This session left a progress entry, not just a transcript.
grep -q '^### Session ' PROGRESS.md || fail "PROGRESS.md has no session entry"
grep -q '^- Evidence captured: .\+' PROGRESS.md || fail "PROGRESS.md records no evidence"

# 4. The verification path still passes.
./verify.sh >/dev/null || fail "./verify.sh does not pass"

echo "accept: harness artifacts, feature list, progress record, and verify.sh all pass"
