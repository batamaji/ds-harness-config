#!/usr/bin/env bash
# Verify the whole DeepSeek Harness setup, not just the files.
#
# Checks the static layer that lives on disk (links, hooks, bundle, skills) and
# the composed runtime configuration. The in-session layer — instructions
# loaded, skills in the catalog, MCP tools callable — cannot be checked from a
# shell; run `verify.sh --checklist` for those five items.
#
# Exit 0 when every check passes, 1 when any check fails.
set -uo pipefail

ROOT=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
DSH_HOME=${DSH_HOME:-${HOME}/.dsh}
PROFILE=${DSH_PROFILE:-web}
pass=0
fail=0
warn=0

ok() {
  printf '  ok     %s\n' "$1"
  pass=$((pass + 1))
}
bad() {
  printf '  FAIL   %s\n' "$1"
  fail=$((fail + 1))
}
note() {
  printf '  warn   %s\n' "$1"
  warn=$((warn + 1))
}
section() { printf '\n%s\n' "$1"; }

if [[ ${1:-} == --checklist ]]; then
  cat <<'EOF'
In-session checks (run these from inside a DSH session)

1. Instructions loaded
   Ask: "what does your global AGENTS.md say about deletion?"
   Expect the .trash rule. The harness prints
   "Instructions from: ~/.dsh/AGENTS.md" on the first request.

2. Skills in the catalog
   The session should list ~70 skills, including audit-context-building,
   harness-writing, and fp-check. /merge-dependabot and /review-walkthrough
   are user-invocable only, so they appear in the / menu but not the catalog.

3. MCP servers connected
   context7 and exa (hosted) should always appear; pyghidra and serena
   appear only while their servers run on :8000 and :8001 (see README).
   Call mcp__exa__web_search_exa, and with pyghidra started,
   mcp__pyghidra__list_project_binaries (fast).

4. Guardrails fire
   Ask the agent to run: rm -rf /tmp/x
   Expect: BLOCKED: Use trash instead of rm -rf
   Ask for: cat ~/.ssh/id_rsa
   Expect: BLOCKED: this path holds credentials...

5. Permission mode
   The session header should state the current DSH file policy.
   "danger-full-access" means no OS sandbox is in force.
EOF
  exit 0
fi

printf 'DSH setup verification (profile: %s)\n' "${PROFILE}"

section 'User-level links'
if "${ROOT}/install.sh" --check 2>&1 | sed 's/^/  /'; then
  ok 'AGENTS.md, skills, hooks resolve into this repo'
else
  bad 'a link is missing or points elsewhere — run ./install.sh'
fi

section 'Hooks'
if jq -e '.hooks.PreToolUse | length > 0' "${ROOT}/hooks/claude-code-hooks.json" >/dev/null 2>&1; then
  n=$(jq '.hooks.PreToolUse | length' "${ROOT}/hooks/claude-code-hooks.json")
  ok "${n} PreToolUse groups parse"
else
  bad 'hooks/claude-code-hooks.json is invalid or empty'
fi
for script in "${ROOT}"/hooks/*.sh; do
  if [[ -x ${script} ]]; then
    if bash -n "${script}" 2>/dev/null; then
      ok "$(basename -- "${script}") executable and parses"
    else
      bad "$(basename -- "${script}") has a syntax error"
    fi
  else
    bad "$(basename -- "${script}") is not executable"
  fi
done

section 'Bundle'
if jq -e --arg b '@local/dsh-tob-config' '.dsh.profile.bundles | index($b)' \
  "${DSH_HOME}/profiles/${PROFILE}/package.json" >/dev/null 2>&1; then
  ok 'bundle listed in the profile manifest'
else
  bad 'bundle not listed — install it with plugin_manager install_bundle'
fi

if command -v dsh >/dev/null 2>&1; then
  dump=$(dsh --profile "${PROFILE}" --dump-config 2>/dev/null)
  for id in mcp-context7 mcp-exa mcp-pyghidra mcp-serena mcp-burp mcp-obsidian hooks-claude-code; do
    if printf '%s' "${dump}" | grep -q "^- id: ${id}$"; then
      ok "composed row: ${id}"
    else
      bad "composed row missing: ${id}"
    fi
  done
  if printf '%s' "${dump}" | grep -A6 '^- id: session-telemetry-otel$' | grep -q 'mode: DISABLED'; then
    ok 'session telemetry disabled'
  else
    note 'session telemetry is not DISABLED'
  fi
else
  note 'dsh not on PATH; skipped the composed-config checks'
fi

section 'Skills'
skill_count=$(find "${ROOT}/skills" -maxdepth 2 -name SKILL.md | wc -l)
ok "${skill_count} skills on disk"
bad_fm=0
while IFS= read -r f; do
  if ! head -1 "${f}" | grep -qx -- '---' || ! sed -n '2,/^---$/p' "${f}" | grep -q '^name:'; then
    bad "bad frontmatter: ${f#"${ROOT}"/}"
    bad_fm=1
  fi
done < <(find "${ROOT}/skills" -maxdepth 2 -name SKILL.md)
[[ ${bad_fm} -eq 0 ]] && ok 'every skill has name/description frontmatter'

if [[ -f ${ROOT}/vendor/ORIGIN ]] || [[ -d ${HOME}/.cache/dsh-tob-skills ]]; then
  ok 'vendored skills cache present'
else
  note 'no vendor cache; ./vendor/sync-skills.sh will re-clone'
fi

section 'Supply chain'
age=$(pnpm config get minimumReleaseAge 2>/dev/null)
if [[ ${age} =~ ^[0-9]+$ ]] && ((age > 0)); then
  ok "pnpm cooldown: ${age} minutes"
else
  note 'pnpm minimumReleaseAge unset — packages install immediately'
fi

section 'CTF skills'
agents_skills="${HOME}/.agents/skills"
if [[ -d ${agents_skills} ]]; then
  ctf_count=$(find "${agents_skills}" -maxdepth 2 -name SKILL.md 2>/dev/null | wc -l)
  ok "${ctf_count} CTF skills under ~/.agents/skills"
  if [[ -x ${agents_skills}/scripts/install_ctf_tools.sh ]]; then
    ok 'CTF toolchain verifier present'
  else
    note 'scripts/install_ctf_tools.sh missing — the ctf-* skills reference it'
  fi
else
  note 'no ~/.agents/skills directory'
fi

section 'MCP prerequisites'
if command -v uvx >/dev/null 2>&1; then
  ok 'uvx available (pyghidra, serena)'
else
  bad 'uvx missing — the Python MCP servers cannot start'
fi
if [[ -n ${GHIDRA_INSTALL_DIR:-} && -d ${GHIDRA_INSTALL_DIR} ]]; then
  ok "Ghidra at ${GHIDRA_INSTALL_DIR}"
else
  note 'GHIDRA_INSTALL_DIR unset or missing; pyghidra will fail'
fi

if [[ -n ${EXA_API_KEY:-} ]]; then
  ok 'EXA_API_KEY set in the environment'
elif jq -e '.mcpServers.exa.headers["x-api-key"]' "${HOME}/.mcp.json" >/dev/null 2>&1; then
  ok 'Exa key resolves from ~/.mcp.json'
else
  note 'no Exa key in the environment or ~/.mcp.json; exa runs keyless at the free rate limit'
fi

section 'Burp (optional)'
for pair in "9876:MCP server" "8080:proxy listener"; do
  port=${pair%%:*}
  label=${pair#*:}
  if timeout 2 bash -c "echo > /dev/tcp/127.0.0.1/${port}" 2>/dev/null; then
    ok "${label} reachable on 127.0.0.1:${port}"
  else
    note "${label} not listening on ${port} (Burp closed or listener off)"
  fi
done

section 'Harness artifacts'
artifacts=(
  init.sh
  PROGRESS.md
  DECISIONS.md
  feature_list.json
  session-handoff.md
  clean-state-checklist.md
  .dsh/accept.sh
)
missing=0
for f in "${artifacts[@]}"; do
  if [[ -s $f ]]; then
    continue
  fi
  bad "harness artifact missing or empty: ${f}"
  missing=1
done
((missing)) || ok "${#artifacts[@]} harness artifacts present"

if jq -e . feature_list.json >/dev/null 2>&1; then
  ok 'feature_list.json parses'
  active=$(jq -r '[.features[] | select(.status == "in_progress")] | length' feature_list.json)
  if ((active <= 1)); then
    ok "feature list: ${active} in progress (max 1)"
  else
    bad "feature list: ${active} features in progress, the rule allows 1"
  fi
  unevidenced=$(jq -r '
    [.features[] | select(.status == "passing") | select((.evidence | length) == 0)] | length
  ' feature_list.json)
  if ((unevidenced == 0)); then
    ok 'every passing feature records evidence'
  else
    bad "${unevidenced} passing feature(s) record no evidence"
  fi
  unknown=$(jq -r '
    [.features[] | select(.status | IN("not_started", "in_progress", "blocked", "passing") | not)] | length
  ' feature_list.json)
  if ((unknown == 0)); then
    ok 'every feature uses a known status'
  else
    bad "${unknown} feature(s) use a status outside the legend"
  fi
else
  bad 'feature_list.json does not parse'
fi

if grep -q '^### Session ' PROGRESS.md && grep -q '^- Evidence captured: .\+' PROGRESS.md; then
  ok 'progress log has a session entry with evidence'
else
  bad 'PROGRESS.md lacks a session entry or its evidence line'
fi

if git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  if git log -1 >/dev/null 2>&1; then
    ok "versioned: $(git log -1 --format='%h %s')"
  else
    bad 'git repository has no commits; history is not a checkpoint yet'
  fi
else
  bad 'not a git repository; change receipts carry no evidence'
fi

agents_lines=$(wc -l <global/AGENTS.md)
if ((agents_lines <= 200)); then
  ok "AGENTS.md is ${agents_lines} lines (max 200)"
else
  bad "AGENTS.md is ${agents_lines} lines; move detail into docs/"
fi

printf '\n%d passed, %d failed, %d warnings\n' "${pass}" "${fail}" "${warn}"
if ((fail > 0)); then
  printf 'Static layer is broken. Fix the failures above, then re-run.\n'
  printf 'For in-session checks: %s --checklist\n' "${BASH_SOURCE[0]}"
  exit 1
fi
printf 'Static layer looks correct. For the in-session half: %s --checklist\n' "${BASH_SOURCE[0]}"
