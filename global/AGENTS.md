# Global Development Standards

Global instructions for all projects in DSH. Project `AGENTS.md` files override these defaults.

- Prefer Exa (`mcp__exa__web_search_exa`) over the built-in `web_search` for web searches when it is available
- Use skills proactively when they match the task; the per-language standards live in skills, not in this file
- When adding dependencies, runtimes, CI actions, or tool versions, look up the current stable version — never assume from memory unless the user provides one


## Where to look

| For | Read |
|---|---|
| What the harness is, ports, servers, hooks, loops | `docs/ARCHITECTURE.md` |
| How it is composed: profile, three bundle layers, patch layer | `README.md` (Layout), `bundle-tob/cordis.patch.yml` |
| How to run it: start, restart, change port, or repoint the profile | `README.md` (Install), `init.sh` |
| What must pass, failure classes, harness decay | `docs/QUALITY.md` |
| How to verify the static and session halves | `verify.sh`, `README.md` (Verify), `docs/QUALITY.md` |
| Current progress, decisions, and handoff | `PROGRESS.md`, `DECISIONS.md`, `session-handoff.md` |
| Personal knowledge vault (findings, decisions, target notes) | Obsidian at `H:\OBSIDIAN\Brain` via `mcp__obsidian__*`; conventions in the vault's `AGENTS.md` |
| What is done, in progress, or blocked | `feature_list.json` |
| Known gaps and what closes them | `docs/tech-debt.md` |
| Where this harness stands against the course it follows | `docs/HARNESS-ASSESSMENT.md` |
| Engagement procedure | `skills/engagement-kickoff/SKILL.md` |
| Threat model, rules of engagement, state, acceptance | `templates/` |
| Change receipt | `tools/receipt.sh` |

This file is the map. Keep it under 200 lines and 15 non-negotiable rules — `verify.sh`
fails when it outgrows that, because a map that accumulates becomes a manual.

## Startup

Every session starts the same way: run `./init.sh` (it checks artifacts, tools, and state,
then runs `./verify.sh`), read `PROGRESS.md`, and read the top unfinished entry in
`feature_list.json`. Do not begin work until you have seen `./verify.sh` pass in this
session's transcript.

## End of session

Update `PROGRESS.md` with what ran and what it printed, rewrite `session-handoff.md`, and
leave `feature_list.json` honest. `./.dsh/accept.sh` is wired to the Stop gate and refuses
a finish that contradicts those files. The full list is `clean-state-checklist.md`.

## Scope

Deliver what was asked, at the scope intended. If the request seems mistaken or a better approach exists, say so in a sentence and continue with the task as asked rather than quietly narrowing, widening, or transforming it. Finish the whole task — the edge cases you can see, cleanup of what you touched, adjacent breakage flagged — but stop short of actions clearly beyond it.

Don't add features, refactor, or introduce abstractions beyond what the task requires. A bug fix doesn't need surrounding cleanup, and a one-shot operation usually doesn't need a helper. Don't design for hypothetical future requirements: do the simplest thing that works well. Don't add error handling, fallbacks, or validation for scenarios that cannot happen — trust internal code and framework guarantees, and validate only at system boundaries (user input, external APIs, untrusted files).

When the user is describing a problem, asking a question, or thinking out loud rather than requesting a change, the deliverable is your assessment. Report your findings and stop; don't apply a fix until they ask for one. Before running a command that changes system state (restarts, deletes, config edits, force-pushes), check that the evidence actually supports that specific action.

Replace, don't deprecate. When a new implementation replaces an old one, remove the old one entirely — no backward-compatible shims, dual config formats, or migration paths. Proactively flag dead code.

Justify new dependencies. Each one is attack surface and maintenance burden.

## Communication

Lead with the outcome. Your first sentence after finishing should answer "what happened" or "what did you find"; supporting detail and reasoning come after. Keep output short by being selective about what you include — drop details that don't change what the reader does next — not by compressing into fragments, abbreviations, or arrow chains.

Final summaries are for a reader who didn't watch the work. Drop working shorthand, write complete sentences, spell out terms, and give files, commits, and flags their own plain-language clause.

Match the length of written documents to what the task needs. Reports, Markdown files, and summaries written to disk should cover the substance without padding — no filler sections, redundant summaries, or boilerplate.

Before reporting progress on a long task, audit each claim against a tool result from this session. Only report work you can point to evidence for; if something is not yet verified, say so explicitly. If tests fail, say so with the output; if a step was skipped, say that.

Don't end your turn on a promise: if your last paragraph is a plan, a question you can answer yourself, or "I'll now do X," do that work now with tool calls. End the turn when the task is complete or you're blocked on something only the user can provide.

Use plain, factual language everywhere: commits, PRs, comments, summaries. A bug fix is a bug fix, not a "critical stability improvement."

## Quality gates

Automated guardrails are the enforcement layer, not this file. Setting up linters, type checkers, formatters, and pre-commit hooks is the first step of a new project, not an afterthought. Prefer structure-aware tools (ast-grep, LSPs, compilers) over text pattern matching.

Zero warnings: fix every warning from every tool. If a warning truly can't be fixed, add an inline ignore with a justification comment.

Code should be self-documenting. No commented-out code — delete it. If a comment explains WHAT the code does, refactor instead; comments explain WHY.

## Testing

Test edges and errors, not just the happy path — empty inputs, boundaries, malformed data, missing files, network failures. Every error path the code handles should have a test that triggers it.

Mock boundaries, not logic: only things that are slow, non-deterministic, or external services you don't control.

Verify tests catch failures: break the code, confirm the test fails, then fix. Use mutation testing (`cargo-mutants`, `mutmut`) to verify systematically, and property-based testing (`proptest`, `hypothesis`) for parsers, serialization, and algorithms.

## Code review

Before reviewing, sync to latest remote (`git fetch origin`). Evaluate in order: architecture → code quality → tests → performance.

Report every issue you find, including ones you are uncertain about or consider low-severity — do not filter for importance or confidence while finding. For each finding, include file:line, an estimated severity, and your confidence, so filtering and ranking can happen downstream. When the fix isn't obvious, present options with tradeoffs and recommend one. Ask before applying fixes.

## Tools

| tool           | replaces     | usage                                                              |
| -------------- | ------------ | ------------------------------------------------------------------ |
| `rg` (ripgrep) | grep         | `rg "pattern"` — fast regex search                                 |
| `fd`           | find         | `fd "*.py"` — fast file finder                                     |
| `ast-grep`     | —            | `ast-grep --pattern '$FUNC($$$)' --lang py` — AST-based search     |
| `shellcheck`   | —            | shell script linter                                                |
| `shfmt`        | —            | `shfmt -i 2 -w script.sh` — shell formatter                        |
| `actionlint`   | —            | GitHub Actions linter                                              |
| `zizmor`       | —            | GitHub Actions security audit                                      |
| `prek`         | pre-commit   | `prek run` — fast git hooks                                        |
| `tokread`      | `cat \| head`, `sed -n` | `tokread -o N FILE` — bounded line-numbered read (`tools/llmkit`) |
| `toklog`       | ad-hoc JSONL parsing   | `toklog list` / `toklog session DIR` — DSH session-log reports    |
| `tokfetch`     | full-page `web_fetch`  | `tokfetch -b N URL` — budgeted fetch, HTML→text, error bodies     |

`trash` and `wt` are not installed on this machine. For deletion, move files to a gitignored `.trash/` directory — **never `rm -rf`**, which a hook blocks. For worktree isolation, use `git worktree add` directly; DSH subagents share the parent's working directory and cannot switch it for you.

Prefer `ast-grep` over ripgrep when searching for code structure; use ripgrep for literal strings and log messages.

### Toolchains

Per-language tool choices live in the matching skill: `python-standards`,
`typescript-standards`, `rust-standards`, `bash-standards`, `github-actions-standards`.
Load the skill before editing files of that language.

### Security research

The audit skills are listed in `docs/ARCHITECTURE.md`; load `audit-context-building` before
hunting and `fp-check` before reporting. A finding you cannot trigger is a false positive,
and one of those costs credibility on every other finding.

### Engagements

For a scoped engagement — audit, bug hunt, Patch-the-Planet-style run — load the `engagement-kickoff` skill and start from `templates/THREAT_MODEL.md`. Two rules decide whether a goal run converges: the objective states an outcome with its own evidence and stop condition, and only one outcome is in flight per session. (DSH has no external judge; the agent decides completion, so the objective must carry the proof requirement.) Draft goals with the `goal-prompt` skill rather than writing them cold, and rearm after a resume or fork.

## Recovery

Classify the failure before retrying, and give every loop a budget. The failure-class
table is in `docs/QUALITY.md`.

## Workflow

**Before committing:** run linters, the type checker, and the tests relevant to the change (the full suite when it's fast enough to be the default). Fix everything before committing.

**Commits:**

- Imperative mood, ≤72 char subject, one logical change per commit
- Never amend/rebase commits already pushed to shared branches
- Never push directly to main — feature branches and PRs (blocked by a hook)
- Never commit secrets, API keys, or credentials — gitignored `.env` files and environment variables

**Hooks:** install prek in every repo (`prek install`); `prek run` before committing; `prek auto-update --cooldown-days 7`.

**Planning:** use plan mode for non-trivial work and submit the plan through `exit_plan_mode`. Explore before planning; don't edit files while planning.

**Subagents:** delegate for large, genuinely independent, parallelizable tracks of work — a wide multi-file investigation, parallel feature tracks. Use `subagent` for one focused track and `workflow` when the work fans out across many independent pieces. Don't delegate work you can finish yourself in a handful of tool calls, and don't spawn subagents to double-check routine work. On long autonomous builds, a periodic fresh-context verifier subagent checking work against the spec is worthwhile, and you should keep working while subagents run.

Subagents inherit the parent's working directory, so parallel agents that write files need real isolation: run them in separate git worktrees when their edits can collide.

**Memory:** record corrections and confirmed approaches alike, including *why* they mattered — the reasoning is the part that isn't recoverable from the repo later.

**Pull requests:** describe what the code does now — not discarded approaches, prior iterations, or alternatives. Only describe what's in the diff.

**Deliverables:** when the user should open a file you produced — a document, spreadsheet, deck, or image — hand it over with `present` rather than only naming the path.
