---
name: review-pr
description: Review a GitHub PR with parallel reviewer subagents, fix the findings, verify the quality pipeline, and push. Invoke as /review-pr <number>.
whenToUse: Use when the user asks to review and fix a pull request, given a PR number or URL.
user-invocable: true
---

# Review and Fix PR

Read PR `$PR_NUMBER` thoroughly using `gh pr view`. Understand the full context: description, linked issues, commit history, and the diff against the base branch.

Detect the upstream repository: if a git remote named `upstream` exists, use it as the canonical repo. Otherwise, fall back to `origin`. Resolve the canonical repo's `owner/name` (e.g. from `git remote get-url upstream`) and store it — use `--repo <owner/name>` on every `gh` command to ensure they target the correct repository. Run `git fetch <upstream-remote>` to ensure you are working with up-to-date code.

Check out the PR branch locally.

Execute every step below sequentially. Do not stop or ask for confirmation at any step.

## 1. Review

Launch three reviewer subagents **in parallel** with the `subagent` tool, all in a single message so they run concurrently. Give each the list of changed files from `git diff --name-only <base>...HEAD` and the diff itself:

| reviewer | focus |
|----------|-------|
| correctness | Logic errors, unhandled cases, security issues |
| tests | Coverage gaps and missing edge cases |
| quality | Project conventions, duplication, dead code, naming |

If the user has `codex` or `gemini` CLIs installed, add a fourth and fifth reviewer running `codex review --base <upstream-remote>/<base-branch>` and a `gemini -p -` pass over the diff, with a 600-second timeout. Skip them silently when the binaries are absent — do not spend a turn reporting the absence.

### Merge findings

Collect results from every reviewer. Deduplicate overlapping findings — if multiple sources flag the same issue, keep the most specific description and note the consensus. Rank every finding by severity:

- **P1** — blocks merge (correctness bugs, security issues)
- **P2** — important (missing error handling, test gaps, logic flaws)
- **P3** — nice to have (style, naming, minor simplifications)
- **P4** — informational (observations, suggestions for future work)

## 2. Fix findings

Address all P1–P3 findings. For each finding, either:

- **Fix it** — apply the change, or
- **Dismiss it** — explain why it's a false positive or not worth the churn (e.g. a stylistic disagreement or an impossible edge case). Document the reasoning inline.

When a fix requires external context — unfamiliar library behavior, unclear API semantics, or an error you don't recognize — search for solutions rather than guessing (`mcp__exa__web_search_exa` when available, else `web_search`).

P4 findings are informational — note them but do not fix unless trivial.

## 3. Verify

### 3a. Discover project checks (CI is the source of truth)

Before running anything, read the project's CI configuration to learn what the project *actually* runs. This takes priority over the fallback tables below.

1. **Read CI workflows.** Scan `.github/workflows/` for the main CI workflow (typically `ci.yml`, `test.yml`, or `build.yml`). Extract:
   - Test commands with feature flags (e.g. `cargo test --features foo,bar`)
   - Lint/format commands with non-default flags
   - Any step that runs a command then checks `git diff --exit-code` — these are **codegen sync checks** (schema generation, snapshot updates, help text, etc.). Record the command.
   - Docs/site build commands (e.g. `make site`, `mkdocs build`)
2. **Read the Makefile** (if present). Cross-reference targets used in CI — these are the ones that matter.
3. **Read `AGENTS.md`** (if present at repo root). It may define project-specific quality gates.

Store the discovered commands. They override the fallback table for any overlapping step.

### 3b. Run the quality pipeline

Detect the project language from manifest files (`Cargo.toml` → Rust, `pyproject.toml`/`setup.py` → Python, `package.json` → Node/TypeScript, `go.mod` → Go). A project may use multiple languages; run checks for each. Load the matching `<language>-standards` skill for flags and tool choices.

Run checks in this order. For each step, use the CI-discovered command if one was found; otherwise fall back to the default.

1. **Build** — compile or bundle
2. **Test** — run the full test suite with the same feature flags CI uses. Iterate on failures until green.
3. **Lint and format** — fix any issues
4. **Extended checks** — per-language extras
5. **Codegen sync** — for every codegen check discovered in 3a, run the command and verify `git diff --exit-code`. If the diff is non-empty, the generated files are stale — regenerate and stage them.
6. **Docs build** — if the changes touch documentation files and a docs build command exists, run it to verify the docs compile.

### Fallback defaults (when CI config is absent or unclear)

| language | build | test | lint | format |
|----------|-------|------|------|--------|
| Rust | `cargo build` | `cargo test` | `cargo clippy -- --deny warnings` | `cargo fmt --check` |
| Python | — | `pytest -q` | `ruff check` | `ruff format --check` |
| Node/TS | per project | `vitest` | `oxlint` | `oxfmt --check` |
| Go | `go build ./...` | `go test ./...` | `golangci-lint run` | `gofmt -l .` |

If a tool is not installed, skip it with a note rather than failing the pipeline.

## 4. Commit and push

- Commit the fixes as a separate commit (do not squash into the original — preserve review history)
- Write a detailed commit message that covers:
  - Subject: `fix: resolve code review findings for PR #$PR_NUMBER`
  - Body: list findings by severity, what was fixed vs dismissed (with brief reasoning), and confirmation that the quality pipeline passes
- Push the branch (regular push, not force-push)
- Delete any todo files in `todos/` that were created by the review and are now resolved

## 5. PR comment

Post a review summary as a PR comment using `gh pr comment $PR_NUMBER --repo <owner/name>`.

Format the comment body as:

```
## Review Summary

### Findings

| # | Severity | Finding | Resolution |
|---|----------|---------|------------|
| 1 | P1 | [description] | Fixed: [what was done] |
| 2 | P2 | [description] | Dismissed: [reasoning] |

### Verification

- **Tests**: [pass/fail count]
- **Lint**: [clean/issues]
- **Format**: [clean/issues]

### Commit

[commit SHA and subject line]
```
