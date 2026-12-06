# The harness, as built

Reference for what exists and where it lives. `AGENTS.md` is the map; this is the detail.

## Layers

| Layer | What runs there |
|---|---|
| Windows | Burp Suite Pro — proxy `127.0.0.1:8080`, MCP extension `127.0.0.1:9876` (SSE at the root, bridged to stdio) |
| WSL | Ubuntu 26.04, mirrored networking; DSH web on `:3080` |
| Harness | Claude Code (stricter) and DeepSeek Harness (`deepseek-flash`, looser) |
| Capability | 75 skills in the catalog, 6 MCP servers, shell and filesystem tools |
| Guardrails | 5 PreToolUse hook commands (2 inline regexes, 3 scripts), the Stop gate, pnpm cooldown, telemetry off |

## MCP servers

| Server | Gives the agent | Needs |
|---|---|---|
| `burp` | 28 tools: proxy history, Repeater, Intruder, scanner issues, Collaborator | Burp running, extension enabled, intercept off |
| `context7` | current library docs | network; hosted at `mcp.context7.com`, no local process |
| `exa` | web search with clean text | network; hosted at `mcp.exa.ai`; `EXA_API_KEY` or the `~/.mcp.json` fallback, keyless otherwise |
| `obsidian` | 20 tools over the vault at `H:\OBSIDIAN\Brain`: read, write, patch, search, tags, commands | Obsidian running with the Local REST API plugin; HTTP port 27123 on loopback; key in `~/.dsh/obsidian-api-key` |
| `pyghidra` | headless decompilation | started by hand on `127.0.0.1:8000` (README, On-demand servers); projects in `/tmp/ghidra-projects` |
| `serena` | symbol-level code navigation | started by hand on `127.0.0.1:8001`; `activate_project` first |

## Skills

62 in this repository — 41 Trail of Bits, 6 curated, 3 vendored reading and writing skills
(`asd-ste100`, `research-paper-writing`, `academic-paper-review`), 12 written here — plus 12
under `~/.agents/skills` and 4 shipped with the agent-preset package: 78 registered, 76 in the
model's catalog after
`/merge-dependabot` and `/review-walkthrough`, which are user-invocable only. Load one
from the `/` menu.

Vendored at a pinned commit with `./vendor/sync-skills.sh` and `./vendor/sync-curated.sh`.
`skills/asd-ste100`, `skills/research-paper-writing`, and `skills/academic-paper-review`
come from their own repositories and are copied by hand at the commit in each `ORIGIN`. Each port keeps an `ORIGIN` file naming its repo and commit — that is the
provenance.

## Hooks

| Hook | Blocks |
|---|---|
| inline ToB regex | recursive deletes; pushing straight to the default branch |
| `deny-dangerous-bash.sh` | sudo, mkfs, dd, force-push, hard reset, download piped into a shell |
| `enforce-package-manager.sh` | `npm` in a pnpm project |
| `deny-sensitive-paths.sh` | credential and cloud paths, shell rc edits |
| `verify-before-stop.sh` | finishing while `.dsh/accept.sh` fails |

Note: the bash guards match the whole command string, including heredoc bodies, so writing
documentation that quotes a blocked pattern is itself blocked. Use the file writer, or
narrow the hook to the first line.

## Loops

Live: turn, goal, subagent, workflow, compaction, jobs.
Off: ralph (`tool-ralph` disabled), agent teams (bundle disabled), schedule (not installed).

## Where things live

`~/.dsh/{AGENTS.md,skills,hooks}` symlink into this repo. Sessions and storages are under
`~/.dsh/sessions` and `~/.dsh/storages`. The profile is `~/.dsh/profiles/web`.

`tools/llmkit` holds the Rust CLIs `tokread`, `toklog`, and `tokfetch`, which cap how many
tokens a read or a fetch spends. `tools/requester-mcp` is the typed MCP front door for the
`recon-requester` skill; it maps tool calls onto that skill's CLI.

## Language toolchains

| Language | Tools | Not |
|---|---|---|
| Python | `uv`, `ruff`, `ty`, `pytest` | pip/poetry, black/flake8/pylint, mypy |
| Node/TS | `pnpm`, `oxlint`, `oxfmt`, `vitest`, `tsc --noEmit` | npm/yarn, eslint, prettier, jest |
| Rust | `cargo clippy -- -D warnings`, `cargo fmt`, `cargo deny` | — |
| Bash | `shellcheck`, `shfmt` | — |
| Actions | `actionlint`, `zizmor` | — |

## Security research skills

Audit method: `audit-context-building`, `differential-review`,
`variant-analysis`, `fp-check`, `vulnerability-triage-brocards`, `post-patch-validation`,
`spec-to-code-compliance`.
Static analysis: `semgrep`, `codeql`, `sarif-parsing`, `semgrep-rule-creator`.
Classes: `constant-time-analysis`, `constant-time-testing`, `zeroize-audit`, `sharp-edges`,
`supply-chain-risk-auditor`, `wycheproof`.
Fuzzing: `harness-writing`, `libfuzzer`, `aflpp`, `cargo-fuzz`, `atheris`, `ruzzy`, `libafl`,
`ossfuzz`, `address-sanitizer`, `coverage-analysis`, `fuzzing-dictionary`, `fuzzing-obstacles`.
Reading code: `c-review`, `rust-review`, `modern-cpp`, `dwarf-expert`.
Web and detection: `ffuf-web-fuzzing`, `wooyun-legacy`, `burpsuite-project-parser`,
`yara-rule-authoring`, `agent-browser`.
