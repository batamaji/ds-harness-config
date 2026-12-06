---
name: engagement-kickoff
description: Set up and run a scoped security engagement end to end — threat model, one-outcome goal, evidence-led run, two-judge validation gauntlet, and findings layout. Use when starting an audit, a bug-hunt run against a target, or a Patch-the-Planet-style engagement.
whenToUse: Use at the start of an engagement, when a run is producing findings nobody can triage, or when a goal keeps running past its useful scope.
---

# Engagement kickoff

A goal in DSH is a persisted objective that drives automatic continuation rounds. Two properties decide whether an engagement works: the outcome is stated so it can terminate, and only one outcome is in flight per session.

**The one structural difference from Codex and Claude Code:** there is no separate small model re-judging your condition each turn. The agent drives itself until it calls the goal complete, hits the round cap, or blocks. So the objective must name the evidence that demonstrates completion, and forbid declaring done without it. A vague success condition does not get caught by a judge; it just burns rounds.

## When this applies

Use this for work that is **scoped and multi-session**: an audit of a repository, a bug hunt against an open-source target, an engagement with a deliverable report. All three share what the method needs — a threat model, a severity bar, more work than one context window holds, and findings a human must validate before anyone acts.

Do not use it for a CTF challenge. The flag is an instant oracle: there is no threat model to write, nothing to dedupe against upstream, and you pivot category every few minutes. A goal actively fights that, because it rewards one fixed outcome over opportunistic pivots. For CTF use the `solve-challenge` dispatcher, timebox per category, and reserve goal mode for a single long grind — a reversing target, a fuzzing campaign — where rounds actually help.

## 0. Lay out the engagement

```
<engagement>/
  THREAT_MODEL.md      attacker powers, out of scope, severity bar, known findings
  STATE.md             compiled facts, decisions, progress, lessons
  GOAL.md              only when the brief outgrows a paragraph; reference it from the goal
  findings/            one file per validated finding, F-001.md upward
  notes/               working notes, candidate triage, dedupe searches
```

## 1. Threat model first

This is the highest-leverage artifact in the whole method. A goal that references a threat model can stay short; a goal that carries scope inline drifts. Copy `templates/THREAT_MODEL.md` and fill every section before writing any goal.

The two sections that prevent most wasted rounds are **attacker powers** (what the attacker does *not* control) and **not a finding** (preconditions that invalidate a candidate). Findings that need local config, CLI flags, installed plugins, or prior code execution are the classic false positives.

## 2. One outcome per session

Never put two outcomes in one goal. Bugs-plus-coverage converges on whichever is easier to measure. The pattern that works:

1. One reconnaissance session enumerates the most promising attack surfaces across the whole target.
2. One session per surface, each with a single narrow outcome.
3. One fully open-ended session to roam what the others were not assigned.

For many targets at once, use the `workflow` tool to fan out one agent per surface rather than running the sessions by hand.

## 3. Write the goal

Do not hand-write it cold. Ask the agent to draft it, then attack the draft:

- **Draft:** "Write a goal prompt for `<target>` from `THREAT_MODEL.md` to find exactly one critical `<class>` reachable by `<attacker>`. Use the `goal-prompt` skill's format."
- **Red-team the draft:** "List the cheapest ways a lazy model could satisfy this goal without doing the work, then revise the criteria to close them."
- **Cut the path instructions.** "Use fuzzing" is the limit. "Build on the existing harness" prescribes a route the model may not need.
- **One sentence of bug class, not the root cause.** Handing over the exact root cause collapsed variant hunting to zero findings for Trail of Bits; a one-line class description surfaced nine.

Then arm it. Either is fine, the command keeps the objective out of model turns:

```
/goal <objective>
```

or in conversation:

```
create_goal(objective="...", max_goal_rounds=<n>)
```

The `goal-prompt` skill in this set carries the full drafting checklist — end state not activity, scope to read, stated check, invariants, stop bound. Use it rather than inventing a format.

### The objective must contain its own exit

Because no judge sits outside the loop, every goal needs:

- **the evidence to produce** — a PoC that triggers, a `findings/F-001.md`, a Semgrep rule that fires on vulnerable and is silent on patched
- **the dedupe step** — search known findings and open issues before reporting
- **the stop condition** — one validated issue, or a round bound, or "blocked: report why"
- **the honesty clause** — "no bug found" is an intermediate result; do not report a candidate you cannot trigger

## 4. Run it

Goal rounds continue until completion, the cap, or a block. Two operational facts:

- **After a session resume or fork, an active goal is disarmed.** Rearm it with `update_goal action=resume` or `/goal resume`, or it will sit idle and look stalled.
- **Pause rather than kill** when you want to think: `/goal pause` preserves the objective and round count.

## 4b. Compile state at the end of each session

Update `STATE.md` before you stop: facts learned, decisions and why, progress, and
lessons that should change the next run. The next session reads that file instead of
replaying history. Run `tools/receipt.sh` to capture the deterministic half of what
changed, then fill its Verified and Not verified sections from tool output only.

## 5. Validate before reporting

No finding goes into a report from the finder alone.

1. **Gate the source.** For a variant hunt, first decide whether the seed issue is a real vulnerability at all; route it to skip, no-variant, or candidate. This keeps effort on the impactful seeds.
2. **Pass 1 — grounding.** Run `fp-check` against the candidate and the threat model. Does it meet the severity bar under the stated attacker powers?
3. **Pass 2 — independent PoC judge.** A fresh `subagent`, ideally on a different model, whose only job is to reproduce and judge. Use the `workflow` tool when you want a different provider or model per judge.
4. **Both must agree.** Two independent passes agreeing is the bar; one enthusiastic pass is not.
5. **Human filter.** Dedupe against known findings and open issues, confirm the bug is real upstream, then draft the submission.

`post-patch-validation` takes over once a fix exists; `vulnerability-triage-brocards` is for reports arriving from outside.

## 6. Report

`findings/F-NNN.md` with: severity and class, file:line, the demonstrated attacker preconditions, the reproduction, impact, and a suggested fix. Report what you can point to output for. A finding you cannot trigger is a false positive, and one of those costs credibility on every other finding in the report.
