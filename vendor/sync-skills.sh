#!/usr/bin/env bash
# Vendor Trail of Bits Claude Code skills into this repo's skills/ directory.
#
# The upstream skills are written for Claude Code: several dispatch to plugin
# slash commands (`/plugin:command`) and agent files that do not exist in DSH.
# This script copies the skill bodies and resources verbatim, copies each
# plugin's agent definitions next to them, and prepends an adaptation header that
# maps those constructs onto `subagent` and `workflow`. It never rewrites the
# methodology itself.
#
# Usage:
#   ./vendor/sync-skills.sh              # sync the curated security set
#   ./vendor/sync-skills.sh --list       # show plugins and skill counts
#   ./vendor/sync-skills.sh --add NAME   # also sync one more plugin
#
# Re-run after bumping PIN to pick up upstream changes. Locally edited skills
# are overwritten, so make local changes in a separate skill directory.
set -euo pipefail

REPO_URL=${TOB_SKILLS_REPO:-https://github.com/trailofbits/skills.git}
PIN=${TOB_SKILLS_PIN:-5c99c03fb8a9ea568432ecbcba5d86e9f4ac2bf0}
ROOT=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
DEST="${ROOT}/skills"
CACHE="${XDG_CACHE_HOME:-${HOME}/.cache}/dsh-tob-skills"
SRC="${CACHE}/${PIN}"

# Curated for security research: audit method, verification, vulnerability
# classes, and the language review skills that pair with it.
PLUGINS=(
  audit-context-building
  differential-review
  variant-analysis
  fp-check
  semgrep-rule-creator
  semgrep-rule-variant-creator
  static-analysis
  constant-time-analysis
  zeroize-audit
  sharp-edges
  spec-to-code-compliance
  supply-chain-risk-auditor
  vulnerability-triage-brocards
  second-opinion
  review-walkthrough
  post-patch-validation
  yara-authoring
  dwarf-expert
  c-review
  rust-review
  modern-cpp
  # Fuzzing, sanitizers, and harness design: AFL++, libFuzzer, cargo-fuzz,
  # Atheris, libAFL, OSS-Fuzz, coverage analysis, and Wycheproof.
  testing-handbook-skills
  # Drafts goal objectives that terminate: the meta-prompt from Patch the Planet.
  goal-prompt
  # Parses .burp project files via the Burp Pro CLI extension.
  burpsuite-project-parser
  # AI agents as the attack surface: audits agentic CI integrations.
  agentic-actions-auditor
)

# Multi-skill bundles, off by default: each adds a large catalog surface.
# building-secure-contracts (11) is Solidity-only and needs solc + slither.
# trailmark (14) targets automotive/embedded standards work.
OPTIONAL=(building-secure-contracts trailmark)

fetch() {
  if [[ ! -d ${SRC}/.git ]]; then
    mkdir -p -- "${CACHE}"
    printf 'cloning %s at %s\n' "${REPO_URL}" "${PIN}"
    git clone --quiet --filter=blob:none --no-checkout "${REPO_URL}" "${SRC}"
    git -C "${SRC}" checkout --quiet "${PIN}"
  fi
}

write_header() {
  local out=$1 plugin=$2
  cat >"${out}" <<EOF
> **DSH adaptation.** Vendored from Trail of Bits' Claude Code plugin set
> (\`trailofbits/skills\`, commit \`${PIN}\`, plugin \`${plugin}\`). The methodology
> below is theirs and unmodified; only the routing is translated:
>
> - Where it says to run a slash command such as \`/${plugin}:something\`, do the
>   underlying work here directly. For per-unit analysis, spawn one \`subagent\`
>   per unit; for fan-out, use the \`workflow\` tool. Write any artifacts to the
>   paths the skill names.
> - Where it names an agent (\`${plugin}:name\`), that agent's original prompt is
>   vendored at \`resources/agents/name.md\`. Spawn a \`subagent\` whose prompt is
>   that file plus the task.
> - DSH has no plugin slash commands, no \`Task\` tool, and no \`CLAUDE.md\`. Use
>   \`subagent\`, \`workflow\`, and \`AGENTS.md\`. A \`allowed-tools\` frontmatter field
>   is a Claude Code concept and is ignored.
EOF
}

inject_header() {
  local file=$1 plugin=$2 hdr tmp
  hdr=$(mktemp)
  tmp=$(mktemp)
  write_header "${hdr}" "${plugin}"
  awk 'NR==FNR { hdr = hdr $0 ORS; next }
       { print }
       $0 == "---" { n++; if (n == 2) printf "\n%s\n", hdr }' "${hdr}" "${file}" >"${tmp}"
  mv -- "${tmp}" "${file}"
  rm -f -- "${hdr}"
}

sync_plugin() {
  local plugin=$1 skill_dir name dest agents=0
  if [[ ! -d ${SRC}/plugins/${plugin}/skills ]]; then
    printf 'skip   %-30s no skills/ directory\n' "${plugin}"
    return 0
  fi
  for skill_dir in "${SRC}/plugins/${plugin}/skills"/*/; do
    name=$(basename -- "${skill_dir}")
    dest="${DEST}/${name}"
    find "${dest}" -mindepth 1 -delete 2>/dev/null || true
    mkdir -p -- "${dest}"
    cp -R -- "${skill_dir}." "${dest}/"
    if compgen -G "${SRC}/plugins/${plugin}/agents/*.md" >/dev/null; then
      mkdir -p -- "${dest}/resources/agents"
      cp -- "${SRC}/plugins/${plugin}/agents/"*.md "${dest}/resources/agents/"
      # shellcheck disable=SC2012  # upstream plugin names are fixed; no spaces or globs
      agents=$(ls "${SRC}/plugins/${plugin}/agents/"*.md | wc -l)
    fi
    # Skill bodies reference helpers as scripts/<file>. Two upstream layouts
    # provide them: a plugin-level scripts/ directory, or tools/scripts/ inside
    # the skill. Neither is where the body says, so put it where it resolves.
    if [[ -d ${SRC}/plugins/${plugin}/scripts && ! -e ${dest}/scripts ]]; then
      cp -R -- "${SRC}/plugins/${plugin}/scripts" "${dest}/scripts"
    fi
    if [[ -d ${dest}/tools/scripts && ! -e ${dest}/scripts ]]; then
      ln -s tools/scripts "${dest}/scripts"
    fi
    printf 'source: %s\ncommit: %s\nplugin: %s\n' "${REPO_URL}" "${PIN}" "${plugin}" >"${dest}/ORIGIN"
    inject_header "${dest}/SKILL.md" "${plugin}"
    printf 'sync   %-30s -> skills/%-28s agents=%s\n' "${plugin}" "${name}" "${agents}"
    agents=0
  done
}

case ${1:-} in
--list)
  fetch
  for p in "${PLUGINS[@]}" "${OPTIONAL[@]}"; do
    # shellcheck disable=SC2012  # upstream plugin names are fixed; no spaces or globs
    n=$(ls -d "${SRC}/plugins/${p}/skills"/*/ 2>/dev/null | wc -l)
    printf '%-32s %s skills\n' "${p}" "${n}"
  done
  exit 0
  ;;
--add)
  [[ -z ${2:-} ]] && {
    printf 'usage: %s --add PLUGIN\n' "$0" >&2
    exit 2
  }
  PLUGINS+=("${2}")
  ;;
'') ;;
*)
  printf 'usage: %s [--list | --add PLUGIN]\n' "$0" >&2
  exit 2
  ;;
esac

fetch
mkdir -p -- "${DEST}"
for plugin in "${PLUGINS[@]}"; do
  sync_plugin "${plugin}"
done

# Fail loudly if anything upstream would shadow our own skills or another port.
dupes=$(grep -h '^name:' "${DEST}"/*/SKILL.md | sed 's/^name: *//' | sort | uniq -d)
if [[ -n ${dupes} ]]; then
  printf 'error: duplicate skill names after sync:\n%s\n' "${dupes}" >&2
  exit 1
fi

printf '\nsynced %d plugins into %s\n' "${#PLUGINS[@]}" "${DEST}"
