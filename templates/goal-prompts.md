# Goal prompts for engagements

Copy a template, fill the `<...>` slots, and keep the outcome clauses. The two
rules that decide whether a run converges:

- **Outcome, not path.** Name what is true when done. "Use fuzzing" is as far as
  path guidance should go; naming the harness to build removes the model's judgment.
- **One outcome per session.** Two outcomes in one goal get uneven optimization.
  For many surfaces, one session each and one open-ended roamer.

DSH has no external judge re-reading your condition each turn: the agent drives
itself until it completes, hits `max_goal_rounds`, or blocks. Every goal below
therefore names its evidence and its stop condition explicitly.

---

## Meta-prompt: let the model draft the goal

Ask this first. The model knows the target and its own shortcuts better than a
cold-written objective does.

```
Write a goal prompt for a DSH goal run. Read THREAT_MODEL.md first.

Target: <repo or component>
Desired outcome: find exactly one <severity> <bug class> reachable by <attacker>
under the attacker powers in THREAT_MODEL.md.

Use the goal-prompt skill's format. The objective must name the evidence that
demonstrates completion, the dedupe step, and a stop condition. Do not tell me
how to find it beyond at most one sentence of technique.
```

## Red-team pass: close the easy outs

Run this on the draft before arming it.

```
You are a lazy model trying to satisfy this goal with the least work:
<paste draft>

List every way you could declare success without doing the intended work —
stubbing, narrowing scope, passing on a subset, claiming a trigger you never ran.
Then revise the goal to close the cheapest three. Do not add a long non-goal list.
```

---

## Template A — one critical issue

Use when the engagement has a severity bar and one class of bug.

```
Audit <TARGET> in this workspace against THREAT_MODEL.md to find exactly one
previously unreported <critical|high> <bug class> reachable in the default
configuration by an attacker who controls only <attacker inputs from the threat
model>. Reject any candidate that requires <out-of-scope preconditions listed in
the threat model>.

First build a concise threat model of realistic entry points and trust
boundaries, then prioritize <2-4 concrete code areas>. Before accepting a
candidate, search <known-findings path> and the open issues for duplicates, then
produce a minimal safe proof that demonstrates <impact> under those attacker
powers. Show the command and its output. If nothing is found after
<max_goal_rounds> rounds, report the surfaces you covered and what you ruled out
instead of extending scope.

Stop after one validated issue. Write it to findings/F-001.md.
```

## Template B — variant hunt from a class

Use after one bug is confirmed. Give the *class*, never the root cause — handing
over the exact root cause collapses the search.

```
The following issue was confirmed in <TARGET>: <one sentence describing the class
of bug and the risky operation, e.g. "length field trusted before allocation in
the chunk parser">.

Find other instances of that class across <TARGET>. Generalize to a query —
Semgrep or CodeQL — that matches the pattern family, run it, and triage every
hit against THREAT_MODEL.md. For each candidate, state the reachable entry point
and reproduce it; drop anything you cannot trigger.

Write validated variants to findings/, one file each, numbered from F-101.
Stop after <N> validated variants or <max_goal_rounds> rounds.
```

## Template C — surface sweep

Use one session per assigned surface. The assignment is what makes this converge;
do not add coverage targets to a bug-hunting goal.

```
Find security bugs in <SUBSYSTEM / DIRECTORY> of <TARGET> only, under
THREAT_MODEL.md. Do not analyze outside that area; another agent covers the rest.

Enumerate the externally reachable paths into this area first, then audit the
state changes behind them. Prefer depth over breadth: one reproducible high-severity
bug beats ten candidates.

Report each candidate with file:line, the attacker preconditions you actually
demonstrated, and the reproduction. Write to findings/. Stop after one validated
issue or <max_goal_rounds> rounds.
```

## Template D — open-ended roamer

Run alongside the assigned sessions. Its job is to find what the assignments missed.

```
Audit <TARGET> under THREAT_MODEL.md for anything the other assigned sessions
would miss. Do not duplicate their areas: <list of assigned surfaces>.

Start from the trust boundaries in the threat model and follow unusual control
flow — error paths, fallbacks, deprecated entry points, unsafe or FFI blocks,
generated code. Report only issues with a demonstrated trigger.

Write to findings/. Stop after one validated issue or <max_goal_rounds> rounds;
if you find nothing, report which surfaces you covered and why they look sound.
```

---

## Arming and steering

```
/goal <objective>                                   # keeps the objective out of model turns
create_goal(objective="<...>", max_goal_rounds=8)   # same, from conversation
```

- `/goal` with no argument shows phase, round count, cap, and valid next commands.
- `/goal pause` to think without losing the objective; `/goal resume` to continue.
- **After a session resume or fork the goal is disarmed** — `update_goal action=resume`
  or `/goal resume`, otherwise it sits idle and looks stalled.
- `max_goal_rounds` is the hard stop. Set it deliberately; a goal with no cap and a
  vague condition is the failure mode the blog calls "find bugs in [X]".

## After the run

Validate before writing anything up: `fp-check` for grounding, then a fresh
`subagent` — ideally on a different model — whose only job is to reproduce and
judge. Both must agree. Then dedupe and draft. See the `engagement-kickoff` skill
for the full gauntlet.
