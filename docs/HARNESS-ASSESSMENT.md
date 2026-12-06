# Harness assessment against Learn Harness Engineering

Cross-check of this repository against [Learn Harness Engineering](https://walkinglabs.github.io/learn-harness-engineering/en/)
(14 lectures, 9 templates, and its DeepSeek Harness breakdown). Written 2026-10-21 from
tool output only: `./verify.sh`, `dsh --profile web --dump-config`, the files in this
repository, and one fresh-context acceptance run.

## Verdict in one line

An unusually strong **agent operating system** with a **missing project-state layer**. The
parts it had built well — instructions, tools, environment, guards — are the parts a harness
can over-invest in; the parts it lacked — startup, progress, feature list, clean state — are
the ones that decide whether a harness survives a week of sessions. The keystone defect was
that none of the durable state had a versioned home.

## The five subsystems (lecture 02)

| Subsystem | Standing before this session | Evidence |
|---|---|---|
| Instructions | Strong, and above the course's own ceiling | `AGENTS.md` 132 lines routing 72 skills; the course recommends 50–200 lines with at most 15 hard rules |
| Tools | Strong | 27 MCP tools across 4 live servers plus 32 harness tools; 189 composed plugin rows |
| Environment | Strong, one deliberate hole | WSL2 mirrored networking, Ghidra, Burp bridge, pnpm 24h cooldown; no OS sandbox (`danger-full-access`) |
| State | Missing | No progress file, no decision log, no feature list, no handoff; session logs were the only record |
| Feedback | Partial | `verify.sh` checks configuration, not behavior; the Stop gate had no `accept.sh`, so it was a nudge |

## The fresh-session test (lecture 03)

The course's acceptance check is five questions answerable from repository contents alone,
with no shell history and no conversation context.

| Question | Answerable before | From where |
|---|---|---|
| What is this system? | Yes | `README.md`, `docs/ARCHITECTURE.md` |
| How is it organized? | Partly | `README.md`; the plugin composition was on no map row |
| How do I run it? | No | only `README.md`; `AGENTS.md` never pointed at it |
| How do I verify it? | Yes | `docs/QUALITY.md` |
| What is the current progress? | **No** | nothing existed to read |

Four of five, and the failure was the one question that needs state rather than narrative.
That is the gap this session closed.

## Template coverage

| Template | Before | Now |
|---|---|---|
| `AGENTS.md` | present, missing Startup/Definition-of-Done/End-of-Session blocks | extended with startup and end-of-session pointers |
| `init.sh` | absent | `./init.sh` |
| progress log | absent | `PROGRESS.md` |
| `feature_list.json` | absent | `feature_list.json` |
| `session-handoff.md` | absent | `session-handoff.md` |
| `clean-state-checklist.md` | absent | `clean-state-checklist.md` |
| acceptance script | example only (`templates/accept.sh.example`) | `.dsh/accept.sh`, wired to the Stop gate |
| `evaluator-rubric.md` | absent | still absent — tracked as `H11` |
| `quality-document.md` | absent | still absent — tracked as `H12` |

## Lecture by lecture

| Lecture | Standing | What it had | What was missing |
|---|---|---|---|
| 01 — harness-induced failure | Partial | Failure-class table and recovery rules (`docs/QUALITY.md`); the "fix the harness, not the model" stance is explicit | No per-failure log, so attribution is memory not record |
| 02 — five subsystems | Now met | All five addressed after this session | State was the empty one |
| 03 — repo as system of record | Now met | Knowledge sits next to code; `AGENTS.md` is the entry file | No git, so no atomic history, no checkpoints, no diff-based review |
| 04 — split instructions | Met, with a violation | Router plus 72 on-demand skills plus `docs/` | `AGENTS.md` exceeds the 120-line ceiling it sets for itself |
| 05 — context across sessions | Now met | Engagement-scoped `templates/STATE.md` proved the pattern | Nothing repo-scoped; `session-handoff.md` and `PROGRESS.md` close it |
| 06 — initialization phase | Now met | — | No startup path: every session re-derived readiness |
| 07 — task boundaries | Partial | One outcome per session is already doctrine (`templates/goal-prompts.md`) | No WIP limit on the repo's own work until `feature_list.json` rules |
| 08 — feature list primitive | Now met, weakly | — | The artifact exists; transitions are still made by the agent, and only invariants are machine-checked |
| 09 — declaring victory early | Now met | Stop gate with a three-attempt cap; `defined done` in `docs/QUALITY.md` | The gate was a nudge because no acceptance script existed |
| 10 — end-to-end verification | Partial | 22 static + behavioral checks in `verify.sh` | The behavioral half (a guard fires, an MCP server answers) was run by hand, not automated |
| 11 — observability | Deliberately partial | Append-only session log (`~/.dsh/sessions/*/session.v4.jsonl.zstd`); change receipt | No live command log: `PostToolUse` is agent-scoped, documented in `docs/tech-debt.md`; telemetry off on purpose |
| 12 — clean state | Now met | `.trash/` instead of deletion | No checklist, no handoff, and the receipt had no git evidence |
| 13 — loop engineering | Partial | `goal`, `subagent`, `workflow`, `jobs`; generator/evaluator split in the engagement skills | The split is not the default for ordinary work |
| 14 — graph engineering | Partial | The `workflow` tool provides nodes, edges, and fan-out | No `graph.md`, no checkpointing; orchestration is written per task |

## What the course says about this harness specifically

The guide's own DeepSeek Harness breakdown describes DSH as "an operating system independent
of the model", where "every part of the product is a plugin, including the model adapter, the
tool registry, the session log, and the agent loop itself". Two consequences hold here:

- **The seams are the strength.** Every mechanism this repository added is a plugin row or a
  mounted hook, not a patch to a core — 189 composed rows with no privileged layer to fork.
  That is why MCP servers, the hooks bridge, and telemetry-off could be layered on without
  touching the runtime.
- **The guide's stated DSH shortfall is exactly what this repo supplies.** It notes DSH lacks
  "a built-in convention like `CLAUDE.md`" and that "greater flexibility means higher
  configuration cost". The symlinked `AGENTS.md` supplies the convention; the cost is the
  189-row composition and a map that had gone stale in three places.

Its one architectural recommendation not yet adopted is worth naming: "model-visible means
logged". The session log satisfies it at the platform level; this repository has no local
view of that log, which is the same gap as lecture 11.

## What moved this session

Git history, startup path, progress record, decision log, feature list, handoff, clean-state
checklist, and an acceptance gate that actually fails. The three stale counts (`19` checks,
`40` vendored skills, `~45` in the catalog) were corrected against measured values, and the
map gained the two rows whose absence made "how do I run it" and "how is it organized"
unanswerable from `AGENTS.md`.

What did not move, and is tracked rather than quietly dropped: a live command log (`H10`), an
evaluator rubric (`H11`), a graded quality document (`H12`), and an OS sandbox (the first item
in `docs/tech-debt.md`).
