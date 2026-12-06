---
name: merge-dependabot
description: Evaluate and merge open dependabot PRs — audit the config, build a transitive dependency map, batch overlapping PRs, evaluate each in parallel subagents, and merge passing PRs sequentially. Invoke as /merge-dependabot <org/repo>.
whenToUse: Use only when the user explicitly asks to triage or merge their dependabot PR queue for a repository.
user-invocable: true
disable-model-invocation: true
---

# Merge Dependabot PRs

Arguments: `$REPO` (org/repo) and optional `$OPTIONS` (`--skip-config-audit` skips Phase 0).

Clone `$REPO` if not already available locally:

```bash
gh repo clone $REPO /tmp/depbot-eval-$(echo "$REPO" | tr '/' '-') -- --depth=50 2>/dev/null || \
  (cd /tmp/depbot-eval-$(echo "$REPO" | tr '/' '-') && git fetch origin)
```

Work from `/tmp/depbot-eval-{repo-slug}` for all subsequent phases. Execute every phase sequentially; do not stop for confirmation.

## Phase 0: Dependabot config audit

Skip if `$OPTIONS` includes `--skip-config-audit`.

Detect ecosystems by indicator files:

| Indicator file(s) | Ecosystem |
|---|---|
| `pyproject.toml` + `uv.lock` | `uv` |
| `pyproject.toml` (no `uv.lock`), `requirements*.txt`, `setup.py` | `pip` |
| `Cargo.toml` | `cargo` |
| `package.json` | `npm` |
| `go.mod` | `gomod` |
| `Gemfile` | `bundler` |
| `Dockerfile`, `docker-compose.yml` | `docker` |
| `.github/workflows/*.yml` | `github-actions` |

Read `.github/dependabot.yml` and verify five conditions:

1. **Coverage** — every detected ecosystem has an `updates` entry with the right `package-ecosystem` and `directory`
2. **uv vs pip** — a directory with both `pyproject.toml` and `uv.lock` MUST use `uv`; `pip` leaves `uv.lock` stale
3. **Schedule** — `schedule.interval: "weekly"`
4. **Cooldown** — `cooldown.default-days: 7`
5. **Grouped updates** — a `groups` key with `patterns: ["*"]` or more specific grouping

If the file is missing or any condition fails, create a corrective PR:

```yaml
- package-ecosystem: "{ecosystem}"
  directory: "/"
  schedule:
    interval: "weekly"
  cooldown:
    default-days: 7
  groups:
    {ecosystem}-dependencies:
      patterns:
        - "*"
```

Preserve any extra fields already present (labels, reviewers, open-pull-requests-limit). Branch `fix/dependabot-config`, commit, push, open the PR, then return to main. Continue to Phase 1 regardless — this PR is non-blocking.

## Phase 1: Discovery and baseline

```bash
gh pr list --repo $REPO --author "app/dependabot" --state open \
  --json number,title,headRefName,labels,files,mergeable
```

If zero PRs are returned, print "No open dependabot PRs for $REPO" and stop.

Categorize each PR: **actions dep** if every changed file is under `.github/`, otherwise **library dep**.

Verify main is healthy before evaluating anything. Check out the default branch (`gh repo view --repo $REPO --json defaultBranchRef`), discover the build and test commands (read CI workflows first, then the Makefile, then language defaults), and run them. If either fails, stop the whole run and report "Main branch build/test is broken. Fix main before processing dependabot PRs." with the error output.

Record the baseline: full dependency tree from the lockfile (`uv pip freeze`, `cargo tree`, `pnpm ls --depth=Infinity`, `go list -m all`, `bundle list`), the passing test list, and the build summary.

## Phase 2: Dependency graph analysis

Parse the lockfile and locate each library PR's bumped package. Two PRs overlap if one bump's package depends on the other's (either direction) or both change the same lockfile section. Group overlapping PRs into **batches**; the rest stay **independent** work units. Actions PRs are always independent.

Sort work units topologically — leaf dependencies first, core/shared last. Process in **waves of 5**. Print the grouping plan before proceeding.

## Phase 3: Parallel evaluation

Fetch each PR branch: `git fetch origin pull/{number}/head:pr-{number}`. Do not use `wt switch` — shallow clones do not support worktrees reliably.

Launch up to five `subagent` calls in a single message (one per work unit), passing the repo path, PR number(s), baseline dependency tree, and discovered build/test commands. Each subagent prompt must instruct:

1. **Checkout** — `git checkout pr-{number}`; for a batch, branch from main and `git merge pr-{a} pr-{b} --no-edit`. Report FAIL with conflicting files if the merge conflicts.
2. **Transitive dependency analysis** — regenerate the tree and diff against the baseline. Report DIRECT CHANGES, TRANSITIVE CHANGES, NEW/REMOVED TRANSITIVE DEPS, and FLAGS (DOWNGRADE, MAJOR BUMP). "Clean transitive dependency change" when there is nothing to report.
3. **Build** — run the build command; on failure report FAIL with exact output and stop.
4. **Test** — run the test command. A failure that also occurs on the main baseline does not count. New failures report FAIL with names and output.
5. **Matrix gap analysis** — read `strategy.matrix` blocks in CI and report tested-locally vs CI-only dimensions. HIGH risk when the dependency has version-specific behavior (ABI, native extensions, CUDA) and CI tests versions you could not; LOW risk for OS or formatting differences.
6. **Verdict** — PASS (build and tests green, no flags, no high-risk gaps), WARN (green but new transitive deps, a major bump, or high-risk gaps), FAIL (build failure, new test failures, or merge conflicts). Format a report with the verdict, dependency analysis, build result, test result, matrix gaps, and concerns.

For actions PRs, the subagent instead: checks out, diffs `.github/`, identifies patch/minor/major and searches for breaking changes on a major bump, runs `actionlint .github/workflows/` distinguishing pre-existing from new errors, and verifies every `uses:` is SHA-pinned with a version comment (tag-only is WARN). Same PASS/WARN/FAIL shape.

## Phase 4: Sequential merge

Process work units in dependency order.

For each PASS verdict:

1. `gh pr review --repo $REPO --approve {number} --body "Automated evaluation: build, tests, and transitive dependency analysis passed."`
2. `gh pr merge --repo $REPO --squash --admin {number}`
3. Confirm `gh pr view --repo $REPO {number} --json state` reports `MERGED`; if not, report the error and continue to the next unit.
4. `git checkout main && git pull origin main`
5. **Re-test the next unit** before merging it: check out its branch, `git merge main --no-edit`, re-run build and tests. If it fails, mark it **SKIPPED** with "Passed independent evaluation but failed after merging prior PRs. Likely conflicts with: {numbers}".

Merge batched PRs sequentially with the same approve-then-merge flow.

**WARN** — do not merge; report the concerns for human review. **FAIL** — do not merge; include full error context.

## Phase 5: Cleanup and report

Return to main and delete local PR branches:

```bash
git checkout main
git branch -D pr-{number} test-batch-{batch_id}
```

Print a summary table with PR, title, type, verdict, action, and notes, followed by totals for merged, skipped-WARN, failed, and skipped-post-merge-conflict. Mention the config PR from Phase 0 if one was created. Then print the full evaluation report for every WARN, FAIL, or SKIPPED PR so the user has the context to decide.
