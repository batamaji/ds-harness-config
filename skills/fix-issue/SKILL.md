---
name: fix-issue
description: End-to-end GitHub issue workflow — research, plan, branch, implement, test, self-review, fix, push, open a PR, and comment on the issue. Invoke as /fix-issue <number>.
whenToUse: Use when the user hands you a GitHub issue number and expects a complete fix with a PR.
user-invocable: true
---

# Fix GitHub Issue

Read GitHub Issue `$ISSUE_NUMBER` from the canonical repo (`gh issue view $ISSUE_NUMBER --repo <owner/name>`) thoroughly. Understand the full context: problem description, acceptance criteria, linked PRs, and any discussion. Follow linked issues, referenced PRs, and external documentation to build complete understanding before planning.

Detect the upstream repository: if a git remote named `upstream` exists, use it as the canonical repo (fetch from it, base branches on it, and submit PRs to it). Otherwise, fall back to `origin`. Resolve the canonical repo's `owner/name` (e.g. from `git remote get-url upstream`) and store it — use `--repo <owner/name>` on every `gh` command. Run `git fetch <upstream-remote>` to ensure you are working with up-to-date code.

Execute every step below sequentially. Do not stop or ask for confirmation at any step.

## 1. Research (if needed)

Before planning, determine if the issue requires external context you don't already have — unfamiliar APIs, protocols, libraries, error messages, or domain-specific concepts. If so, search (`mcp__exa__web_search_exa` when available, else `web_search`) for:

- Official documentation for referenced libraries or APIs
- Known solutions for the error messages or symptoms described
- Implementation patterns used by similar projects

Skip this step for straightforward bugs where the fix is clear from the codebase alone.

## 2. Plan

Write a detailed implementation plan to `plan-issue-$ISSUE_NUMBER.md` in the repo root. The plan must:

- Summarize the issue requirements
- List every file to create or modify
- Describe the approach and key design decisions
- Call out risks or open questions
- Reference relevant code paths by file:line

## 3. Create branch

Create the working branch before writing any code so changes are never left uncommitted on main.

- Determine the branch prefix from the issue type: `fix/` for bugs, `feat/` for features, `refactor/` for refactors, `docs/` for documentation. When ambiguous, use `fix/`.
- Create a branch named `{prefix}issue-$ISSUE_NUMBER` based on the upstream remote's main branch (e.g. `upstream/main` if the `upstream` remote exists, otherwise `origin/main`)

## 4. Implement

Implement the plan across all necessary files. Follow the project's `AGENTS.md` standards and load the matching `<language>-standards` skill. Keep changes minimal and focused on the issue requirements — no speculative features.

Add tests for the changed behavior as part of implementation — tests are code, not a quality gate.

When stuck during implementation — a confusing error, an unfamiliar API, or an approach that isn't working — search for solutions rather than spinning.

## 5. Build, test, lint

### 5a. Discover project checks (CI is the source of truth)

Before running anything, read the project's CI configuration to learn what the project *actually* runs. This takes priority over the fallback defaults below.

1. **Read CI workflows.** Scan `.github/workflows/` for the main CI workflow (typically `ci.yml`, `test.yml`, or `build.yml`). Extract test commands with their feature flags, lint/format commands with non-default flags, any step that runs a command then checks `git diff --exit-code` (a **codegen sync check** — record the command), and docs/site build commands.
2. **Read the Makefile** (if present). Cross-reference targets used in CI — these are the ones that matter.
3. **Read `AGENTS.md`** (if present). It may define project-specific quality gates.

Store the discovered commands. They override the fallback table for any overlapping step.

### 5b. Run the quality pipeline

Detect the project language from manifest files (`Cargo.toml` → Rust, `pyproject.toml`/`setup.py` → Python, `package.json` → Node/TypeScript, `go.mod` → Go). A project may use multiple languages; run checks for each.

Run checks in this order. For each step, use the CI-discovered command if one was found; otherwise fall back to the default.

1. **Build** — compile or bundle
2. **Test** — run the full test suite with the same feature flags CI uses. Iterate on failures until green.
3. **Lint and format** — fix any issues
4. **Extended checks** — per-language extras (supply chain, `cargo careful`, `pip-audit`)
5. **Codegen sync** — for every codegen check discovered in 5a, run the command and verify `git diff --exit-code`. If the diff is non-empty, the generated files are stale — regenerate and stage them.
6. **Docs build** — if the changes touch documentation files and a docs build command exists, run it to verify the docs compile.

### Fallback defaults (when CI config is absent or unclear)

| language | build | test | lint | format |
|----------|-------|------|------|--------|
| Rust | `cargo build` | `cargo test` | `cargo clippy -- --deny warnings` | `cargo fmt --check` |
| Python | — | `pytest -q` | `ruff check` | `ruff format --check` |
| Node/TS | per project | `vitest` | `oxlint` | `oxfmt --check` |
| Go | `go build ./...` | `go test ./...` | `golangci-lint run` | `gofmt -l .` |

If a tool is not installed, skip it with a note rather than failing the pipeline.

## 6. Self-review

For docs-only changes, do a focused manual review (verify links, check prose accuracy, confirm rendering). For code changes, run the `review-pr` procedure against the diff: launch three reviewer subagents in parallel — correctness, tests, quality — and produce a list of findings ranked by severity (P1 = blocks merge, P2 = important, P3 = nice to have).

## 7. Fix findings

Address all P1–P3 findings. For each finding, either:

- **Fix it** — apply the change, or
- **Dismiss it** — explain why it's a false positive or not worth the churn. Document the reasoning inline.

Then re-run the full quality pipeline (build, test, lint). Iterate until clean.

## 8. Commit and push

- Delete the plan file (`plan-issue-$ISSUE_NUMBER.md`) — it was a working artifact and should not be committed
- Commit all changes with a conventional commit message referencing the issue
- Push the branch

## 9. Create PR

Create a PR with:

- A concise title (under 70 chars)
- A description that maps changes back to the issue requirements
- Link to the issue with "Closes #$ISSUE_NUMBER" (or "Refs" if it doesn't fully close it)
- If an `upstream` remote exists, submit the PR to the upstream repo using `gh pr create --repo <upstream-owner/repo>`

## 10. Comment on issue

Post a summary comment on Issue `$ISSUE_NUMBER` in the canonical repo (`gh issue comment $ISSUE_NUMBER --repo <owner/name>`) linking to the PR. Include:

- What was implemented (1–3 bullet points)
- Key design decisions
- Link to the PR
