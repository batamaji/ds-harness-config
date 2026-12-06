# Parity with trailofbits/claude-code-config

Compared on 2026-11-11 against `trailofbits/claude-code-config` at commit
`2109be998c09f0c271fb9f46a283bbc92db5b5a7` (2026-08-24). The upstream checkout
was `git clone --depth 1 https://github.com/trailofbits/claude-code-config.git`;
commands below use `/tmp/tob-ccc` for it. The local side is this repository.

Verdicts are decided from files, not from this repository's README. Definitions:

- **equivalent** — same purpose and materially the same content; only the
  loading or delivery mechanism differs.
- **adapted** — same purpose, but content or implementation was changed for DSH.
- **missing** — no working counterpart exists.

Body comparisons below strip YAML frontmatter with
`awk 'BEGIN{c=0} /^---$/{c++; next} c>=2' FILE`, so the `paths:` to `whenToUse`
replacement does not count as a content change.

## Upstream file inventory

One row per file in the upstream tree (17 files).

| upstream file | local counterpart | verdict | evidence |
|---|---|---|---|
| `.claude/commands/trailofbits/config.md` | `install.sh` | adapted | Upstream is an in-session wizard: per-component multi-select, `settings.json` merge, rules frontmatter re-check after fetch. Local `./install.sh --help` prints `usage: install.sh [--uninstall] [--check]`; `./install.sh --check` prints three `ok` lines for `AGENTS.md`, `skills`, `hooks`. There is no per-component selection and no merge step. |
| `.gitignore` | `.gitignore` | adapted | Superset. `comm -23 <(sort /tmp/tob-ccc/.gitignore) <(sort .gitignore)` prints nothing, so every upstream pattern is present; `comm -13` shows six local additions (`.trash/`, `__pycache__/`, `*.pyc`, `node_modules/`, `receipts/`, comment line). |
| `README.md` | `README.md` | adapted | `wc -l` prints 641 upstream, 239 local. Upstream is a setup and usage tutorial; the local README documents install, verification, composition, and the known gaps of the port. |
| `claude-md-template.md` | `global/AGENTS.md` | adapted | `grep '^## '`: upstream has Scope, Communication, Quality gates, Testing, Code review, Tools, Workflow. Local keeps all seven (text carried over) and adds Where to look, Startup, End of session, and Recovery. Tools and Toolchains are rewritten to point at skills instead of `~/.claude/rules/`. |
| `commands/fix-issue.md` | `skills/fix-issue/SKILL.md` | adapted | Same ten-step workflow. `@arguments` and `@description` become skill frontmatter; reviewer `Task` agents become `subagent` calls (`grep -c subagent` prints 1 locally); the Exa lookup gains a `web_search` fallback. |
| `commands/merge-dependabot.md` | `skills/merge-dependabot/SKILL.md` | adapted | Same phases and ecosystem table. Parallel `Task` subagents become `subagent` calls (`grep -c subagent` prints 3); `disable-model-invocation: true` is carried over so it stays user-only. |
| `commands/review-pr.md` | `skills/review-pr/SKILL.md` | adapted | Upstream's `pr-review-toolkit` agents (`grep -c "Task tool"` prints 2) become three local reviewer subagents (`grep -c subagent` prints 2), and the codex/gemini second opinion is kept with a 600-second timeout. |
| `hooks/enforce-package-manager.sh` | `hooks/enforce-package-manager.sh` | adapted | Same guard, generalized: the trigger also accepts `pnpm-workspace.yaml`, and the blocked-command pattern enumerates npm subcommands instead of only `^npm\s`. `diff` shows the header, the input read, and the pattern changed. |
| `hooks/log-gam.sh` | none | missing | `ls hooks/` lists only `claude-code-hooks.json`, `deny-dangerous-bash.sh`, `deny-sensitive-paths.sh`, `enforce-package-manager.sh`, `verify-before-stop.sh`. The attempt was retired to `.trash/log-bash.sh.unwired` because `PostToolUse` is emitted on an agent-scoped target and the host-mounted bridge never receives it (README, Hardening). |
| `mcp-template.json` | `bundle-tob/cordis.patch.yml` | adapted | Upstream declares two servers (context7, exa) in JSON. The bundle uses `@deepseek-ai/dsh-mcp-client` rows; `grep -c dsh-mcp-client` prints 6 (context7, exa, pyghidra, serena, burp, obsidian). The Exa key resolves from the environment, then `~/.mcp.json`. |
| `rules/bash.md` | `skills/bash-standards/SKILL.md` | adapted | Body diff (frontmatter stripped) is 5 lines: the local skill adds an "Extensionless scripts" section explaining that `whenToUse` matches extensions only. |
| `rules/github-actions.md` | `skills/github-actions-standards/SKILL.md` | equivalent | Body diff (frontmatter stripped) prints nothing. The `paths:` frontmatter is replaced by `whenToUse`, which is the only change. |
| `rules/python.md` | `skills/python-standards/SKILL.md` | equivalent | Body diff (frontmatter stripped) prints nothing. |
| `rules/rust.md` | `skills/rust-standards/SKILL.md` | equivalent | Body diff (frontmatter stripped) prints nothing. |
| `rules/typescript.md` | `skills/typescript-standards/SKILL.md` | equivalent | Body diff (frontmatter stripped) prints nothing. |
| `scripts/statusline.sh` | none | missing | No statusline script exists. The only reference is README line 56, which says the Web UI already shows model, context, and cost, so the parser for Claude Code's `context_window` and `cost` JSON is not ported. |
| `settings.json` | `hooks/claude-code-hooks.json`, `hooks/deny-dangerous-bash.sh`, `hooks/deny-sensitive-paths.sh`, `bundle-tob/cordis.patch.yml` | adapted | Per-key accounting in the next table. The `rm -rf` and push-to-main hook commands are copied verbatim into `hooks/claude-code-hooks.json`; `permissions.deny` Bash patterns and path families become the two `deny-*` scripts; `DISABLE_TELEMETRY` becomes the `session-telemetry-otel` row with `mode: DISABLED`. |

## settings.json, key by key

`jq -r 'keys[]' /tmp/tob-ccc/settings.json` prints `$schema`,
`cleanupPeriodDays`, `enableAllProjectMcpServers`, `env`, `hooks`,
`permissions`, `statusLine`.

| upstream key | local disposition | evidence |
|---|---|---|
| `cleanupPeriodDays: 365` | no counterpart | README, "Differences from the Claude Code original", states that session retention is not a configurable field here; no row in `bundle-tob` sets it. |
| `env.DISABLE_TELEMETRY` | carried over | `bundle-tob/cordis.patch.yml` sets `mode: DISABLED` on `session-telemetry-otel`, restating every base-layer field. |
| `env.DISABLE_ERROR_REPORTING`, `CLAUDE_CODE_DISABLE_FEEDBACK_SURVEY`, `CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS`, `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH` | no DSH equivalent | These name Claude Code features (agent teams, spawn depth) that DSH does not implement the same way; nothing in this repository sets them. |
| `enableAllProjectMcpServers: false` | no counterpart | DSH has no per-project MCP auto-load; the bundle's rows are the whole MCP surface. |
| `permissions.deny` Bash entries | carried over | The `rm -rf` and `git push ... main` commands appear verbatim in `hooks/claude-code-hooks.json`; `deny-dangerous-bash.sh` adds `sudo`/`su`, disk tools, force-push, `git reset --hard`, and pipe-to-shell. |
| `permissions.deny` Read/Edit entries | partial | `deny-sensitive-paths.sh` covers `.ssh`, `.gnupg`, `.aws`, `.azure`, `.kube`, `.config/gh`, `.git-credentials`, `.docker/config.json`, `.npmrc`, `.pypirc`, `.gem/credentials`, Keychains, and shell rc edits. It does not cover `~/.npm/**` or the wallet paths (`metamask`, `electrum`, `exodus`, `phantom`, `solflare`). |
| `hooks` | carried over | `hooks/claude-code-hooks.json` is read by the `hooks-claude-code` bundle row via `configPath`; `jq` on that file prints `PreToolUse` and `Stop` as its two keys. |
| `statusLine` | missing | No statusline script or row exists. |

## README "How each piece maps" audit

The ten data rows of `README.md` lines 48-57. Verdicts: **confirmed** when the
claim holds as written, **confirmed, incomplete** when the mechanism exists but
the row omits part of the truth.

| # | claim | verdict | evidence |
|---|---|---|---|
| 1 | `~/.claude/CLAUDE.md` maps to `~/.dsh/AGENTS.md` loaded by `dsh-agent-instructions` | confirmed | `dsh-agent-instructions` is installed in the harness package tree, and this session's system prompt carries a block headed `Instructions from: ~/.dsh/AGENTS.md`, with the personal `~/.agents/AGENTS.md` layered after it. |
| 2 | `rules/*.md` with `paths:` become on-demand `skills/*-standards/`, named in the AGENTS.md toolchain table | confirmed | `rg '^paths:' skills/*/SKILL.md` prints nothing, so no skill is path-scoped; `global/AGENTS.md` names all five standards skills under Toolchains. |
| 3 | `commands/*.md` become user-invocable skills | confirmed | `skills/review-pr`, `skills/fix-issue`, and `skills/merge-dependabot` exist with `user-invocable: true`; `merge-dependabot` also sets `disable-model-invocation: true`. |
| 4 | `settings.json` hooks run through `hooks/claude-code-hooks.json` and `dsh-hooks-claude-code` | confirmed | `bundle-tob/cordis.patch.yml` has row `hooks-claude-code` with `name: '@deepseek-ai/dsh-hooks-claude-code'` and `configPath` pointing at `~/.dsh/hooks/claude-code-hooks.json`. |
| 5 | `permissions.deny` Read/Edit are reproduced by `deny-sensitive-paths.sh` | confirmed, incomplete | The hook reproduces most families; `~/.npm/**` and the five wallet paths in the upstream list have no equivalent. |
| 6 | `permissions.deny` Bash becomes the ToB regexes plus `deny-dangerous-bash.sh` | confirmed | Both upstream hook commands are present verbatim in `hooks/claude-code-hooks.json`; `deny-dangerous-bash.sh` covers the remaining Bash deny patterns. |
| 7 | `~/.mcp.json` becomes `bundle-tob` rows for Context7, Exa, pyghidra, and serena | confirmed, incomplete | All four exist, plus `mcp-burp` and `mcp-obsidian`; `grep -c dsh-mcp-client bundle-tob/cordis.patch.yml` prints 6, so the row's list is stale. |
| 8 | `DISABLE_TELEMETRY` becomes `session-telemetry-otel: mode: DISABLED` | confirmed | The row is present with `mode: DISABLED` and the full base config restated. |
| 9 | `statusLine` has no counterpart because the Web UI shows model, context, and cost | confirmed | No statusline file exists in the repository. The UI half of the claim is about the running harness, not this repository, and is not verifiable from files. |
| 10 | `/sandbox` maps to permission presets already configured in the profile | confirmed | `~/.dsh/profiles/web/cordis.patch.yml` declares `dsh-permission-presets` with read-only, workspace-write, and danger-full-access presets; this repository contains no permission configuration. |

## Gaps and local-only additions

What is genuinely missing, in order of impact:

1. **Audit logging (`log-gam.sh`)** — no working counterpart. The bridge sees
   `PreToolUse` but not `PostToolUse`, so mutation logging needs a plugin mounted
   inside the agent preset. The retired script is `.trash/log-bash.sh.unwired`.
2. **Statusline** — no counterpart. Deliberate: the DSH Web UI renders the same
   fields, and the upstream script parses Claude Code JSON that DSH never emits.
3. **Credential deny list** — `~/.npm/**` and the wallet directories
   (`metamask`, `electrum`, `exodus`, `phantom`, `solflare`) are not covered by
   `deny-sensitive-paths.sh`.
4. **Installer wizard** — `install.sh` installs and checks links but has no
   component selection, no `settings.json` merge, and no post-write frontmatter
   validation, all of which the upstream `config` command performs.
5. **Settings with no equivalent** — `cleanupPeriodDays`,
   `enableAllProjectMcpServers`, and the four `env` keys other than
   `DISABLE_TELEMETRY` (`DISABLE_ERROR_REPORTING`,
   `CLAUDE_CODE_DISABLE_FEEDBACK_SURVEY`, `CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS`,
   `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH`) do not exist on the DSH side, so a reader
   porting them by hand will not find them.

What exists locally but not upstream, and is therefore not a parity failure:

- Six MCP rows instead of two (pyghidra, serena, burp, obsidian added).
- 61 skills, including the Trail of Bits audit set and the goal-prompt workflow.
- A `Stop` gate (`verify-before-stop.sh`, `.dsh/accept.sh`) and `verify.sh`.
- Harness state files (`PROGRESS.md`, `DECISIONS.md`, `feature_list.json`,
  `session-handoff.md`) and engagement templates.
- The upstream README's 641-line setup and usage tutorial is not ported; the
  local README documents this port instead.
