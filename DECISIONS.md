# Decisions

One entry per choice a future session would otherwise re-litigate. Each entry states
the decision, the reason, the alternative that was rejected, and the constraint that
would reopen it.

## D1 — Put this repository under git, locally, with no remote

- Decision: `git init` in place; one initial commit; no remote configured.
- Reason: `tools/receipt.sh` reports "no change evidence available" without a repository,
  so the change receipt was pure narrative, and five of the course mechanisms (repository
  as system of record, commits as checkpoints, clean-state handoff, diff-based review,
  rollback for a config that is symlinked live into `~/.dsh`) depend on version history.
- Rejected: leaving it unversioned and relying on `.trash/` for rollback.
- Reopen if: the repository gains a remote or a second contributor, at which point the
  "never push to main" rule needs a branch workflow to be chosen.

## D2 — Name the state files `PROGRESS.md` and `DECISIONS.md`

- Decision: use the names lecture 05 prescribes, not the course templates' `claude-progress.md`.
- Reason: the course itself annotates `claude-progress.md` as "a historical course
  convention, not a Claude Code requirement". This harness is not Claude Code, and a
  Claude-named file in a DSH repository is misinformation.
- Rejected: copying `claude-progress.md` verbatim from the template.
- Reopen if: the repository is ever consumed by tooling that expects the course filename.

## D3 — `feature_list.json` at the repository root

- Decision: root, alongside `PROGRESS.md`, not `docs/features.md` as lecture 08's prose says.
- Reason: the course's own template ships `feature_list.json`, `init.sh` reads it on the
  startup path, and the verifier asserts it. A root-level machine-readable file is easier
  to point at from a hook than prose under `docs/`.
- Rejected: `docs/features.md` in Markdown, which no check can parse without a convention.
- Reopen if: the list outgrows a single screen and needs prose context per feature.

## D4 — `verify.sh` stays dependency-free and gains a harness section

- Decision: extend the existing bash verifier rather than introduce pytest or a runner.
- Reason: the verifier is the one check that runs both from a shell and from the Stop
  gate. Adding a language runtime to it would make the gate depend on that runtime.
- Rejected: a Python test suite for the harness artifacts.
- Reopen if: the checks need real assertions on structured data beyond what `jq -e` gives.

## D5 — Observability stays log-based; telemetry stays off

- Decision: mine `~/.dsh/sessions/*/session.v4.jsonl.zstd` after the fact; do not re-enable
  the OTel exporter; do not fabricate a live command log through the hooks bridge.
- Reason: `PostToolUse` is emitted on an agent-scoped target, so a host-mounted bridge
  listener never receives it — a documented dead end. Session telemetry was disabled
  deliberately, and turning it back on to satisfy an observability goal would trade a
  privacy decision for a metric.
- Rejected: re-enabling `session-telemetry-otel` and calling that observability.
- Reopen if: a native plugin can mount on the session seam and write a local command log.

## D6 — `AGENTS.md` remains a router; the new sections are pointers

- Decision: add a startup block and an end-of-session block that name files, not workflow prose.
- Reason: lecture 04's failure mode is an entry file that grows with every incident. The
  detailed procedures live in `PROGRESS.md`, `session-handoff.md`, and `docs/QUALITY.md`.
- Rejected: inlining the startup checklist and clean-state checklist into `AGENTS.md`.
- Reopen if: `AGENTS.md` passes its own 120-line rule.

## D7 — The vault link rides the plugin's own MCP server over loopback HTTP

- Decision: `mcp-obsidian` is a Streamable HTTP row pointing at `http://127.0.0.1:27123/mcp/`,
  served by the Obsidian Local REST API plugin itself, with the API key mirrored into
  `~/.dsh/obsidian-api-key` (mode 600) and read at connection time.
- Reason: the plugin ships an MCP server with 20 vault tools and live Obsidian state, so no
  third-party package and no extra child process are needed. Its HTTPS endpoint on 27124 uses
  a locally generated CA that the harness process cannot trust without `NODE_EXTRA_CA_CERTS`
  and a restart; the loopback HTTP port avoids that entirely and stays local.
- Rejected: `uvx mcp-obsidian` (third-party bridge, extra process, and its PyPI 0.2.2 release
  hardcodes host and port), and HTTPS with a trusted certificate.
- Reopen if: the plugin drops the HTTP endpoint, loopback plaintext stops being acceptable, or
  the vault stops living on the Windows side.

## D8 — Pre-commit runs locally installed tools; vendored skills are excluded

- Decision: a root `.pre-commit-config.yaml` wires `check-json`, `check-added-large-files`,
  `detect-private-key`, plus `shellcheck` and `shfmt` as `language: system` hooks, installed
  with `prek install`. The `skills/` tree is excluded from every hook.
- Reason: `prek` was installed but no repository ran it, so the AGENTS.md rule was unenforced.
  The shell tools are already installed and versioned by the harness, so a third-party hook
  package would pin a second copy for no gain. `vendor/sync-skills.sh` overwrites `skills/` on
  every re-sync, so formatting or linting there would be undone.
- Rejected: the `shellcheck-precommit` and `pre-commit-shfmt` repositories (extra pins for
  binaries already present), and fixing the lint findings only once without a hook (they
  return on the next edit).
- Reopen if: the hooks need to run where the system tools are absent (then switch to the
  pinned hook repos or a container), or `skills/` stops being overwritten.

## D9 — Hosted Context7 and Exa; pyghidra and Serena run only on demand

- Decision: `mcp-context7` and `mcp-exa` connect to the vendors' hosted Streamable HTTP
  endpoints (`https://mcp.context7.com/mcp`, `https://mcp.exa.ai/mcp`, key in an
  `x-api-key` header). `mcp-pyghidra` and `mcp-serena` point at local Streamable HTTP
  servers on `127.0.0.1:8000` and `:8001` that are started by hand, with the long reconnect
  budget the Burp row already uses. Claude Code's `~/.mcp.json` uses the same hosted
  endpoints.
- Reason: memory. Measured idle on this machine: the `npx` launchers cost about 250 MB
  (Context7) and 290 MB (Exa) each, more than half of it the npm wrapper, and both ran twice,
  once per agent. pyghidra-mcp idles at about 390 MB and Serena at about 140 MB plus language
  servers, yet they were resident for every session although Trail of Bits lists them only
  "for specific workflows". The local Context7 and Exa servers send queries to the same
  vendors' APIs, so hosting changes nothing about where data goes. One pyghidra server on
  :8000 also serves Claude Code's existing entry.
- Rejected: globally installed binaries instead of `npx` (saves the wrapper, keeps a resident
  server); disabling pyghidra and Serena outright (loses them until the config is edited
  back); the Burp row's direct `/mcp` URL for now (the installed extension is 1.3.0, and
  `/mcp` first ships in 1.4.0).
- Reopen if: work moves offline, a hosted endpoint changes its auth or rate limits, or
  reversing becomes a daily task and starting the server by hand costs more than the memory.
