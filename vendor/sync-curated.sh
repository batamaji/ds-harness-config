#!/usr/bin/env bash
# Vendor Trail of Bits' CURATED third-party skills (trailofbits/skills-curated).
#
# Separate from sync-skills.sh because it is a different repository, a different
# review process, and a different pin. Skills land in the same skills/ tree, so a
# name collision with the main repo fails the run instead of silently overwriting.
set -euo pipefail

REPO_URL=${TOB_CURATED_REPO:-https://github.com/trailofbits/skills-curated.git}
PIN=${TOB_CURATED_PIN:-6d05be4889017b06fb15069f371afd220daffb62}
ROOT=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
DEST="${ROOT}/skills"
CACHE="${XDG_CACHE_HOME:-${HOME}/.cache}/dsh-tob-curated"
SRC="${CACHE}/${PIN}"

# Web bug bounty and engagement support. Deliberately short: each addition is a
# third-party skill, so it earns its place by closing a real gap.
#   ffuf-web-fuzzing            directory, subdomain, and parameter fuzzing
#   wooyun-legacy               web methodology distilled from 88k real reports
#   openai-security-threat-model repository-grounded threat modelling
PLUGINS=(ffuf-web-fuzzing wooyun-legacy openai-security-threat-model humanizer last30days skill-extractor)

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
> **DSH adaptation, curated set.** Vendored from \`trailofbits/skills-curated\`
> (commit \`${PIN}\`, plugin \`${plugin}\`). This repository is third-party skills
> that Trail of Bits reviewed and approved; it is not their own work. The content
> below is unmodified except for this note.
>
> Where it names a slash command or a Claude Code agent, do that work here with
> \`subagent\` (one child per unit) or \`workflow\` (fan-out). \`Task\` is \`subagent\`,
> \`CLAUDE.md\` is \`AGENTS.md\`, and \`allowed-tools\` is ignored.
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

fetch
mkdir -p -- "${DEST}"

for plugin in "${PLUGINS[@]}"; do
  if [[ ! -d ${SRC}/plugins/${plugin}/skills ]]; then
    printf 'skip   %-30s no skills/ directory\n' "${plugin}"
    continue
  fi
  for skill_dir in "${SRC}/plugins/${plugin}/skills"/*/; do
    name=$(basename -- "${skill_dir}")
    dest="${DEST}/${name}"
    if [[ -d ${dest} && ! -f ${dest}/ORIGIN ]]; then
      printf 'error: %s already exists and is not a curated port; refusing to overwrite\n' "${name}" >&2
      exit 1
    fi
    find "${dest}" -mindepth 1 -delete 2>/dev/null || true
    mkdir -p -- "${dest}"
    cp -R -- "${skill_dir}." "${dest}/"
    # Skill bodies reference helpers as scripts/<file>; some plugins keep them
    # at plugin level rather than inside the skill directory.
    if [[ -d ${SRC}/plugins/${plugin}/scripts && ! -e ${dest}/scripts ]]; then
      cp -R -- "${SRC}/plugins/${plugin}/scripts" "${dest}/scripts"
    fi
    if [[ -d ${dest}/tools/scripts && ! -e ${dest}/scripts ]]; then
      ln -s tools/scripts "${dest}/scripts"
    fi
    printf 'source: %s\ncommit: %s\nplugin: %s\n' "${REPO_URL}" "${PIN}" "${plugin}" >"${dest}/ORIGIN"
    inject_header "${dest}/SKILL.md" "${plugin}"
    printf 'sync   %-30s -> skills/%-30s\n' "${plugin}" "${name}"
  done
done

printf '\nsynced %d curated plugins into %s\n' "${#PLUGINS[@]}" "${DEST}"
