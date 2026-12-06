# What must pass

Mechanical checks, not prose. If a rule matters repeatedly it belongs here or in a hook,
not in `AGENTS.md`.

## Before saying a task is done

1. `./verify.sh` — 31 static checks, exit 0.
2. If the workspace has `.dsh/accept.sh`, it must exit 0. The Stop gate enforces this,
   with a cap of three attempts so a broken check cannot trap the session.
3. `./tools/receipt.sh` — write the change receipt, then fill Verified and Not verified
   from tool output only.
4. `clean-state-checklist.md` — every box true, including a rewritten `session-handoff.md`
   and a `feature_list.json` that matches reality.

## Recovery: classify before retrying

| Failure | Response |
|---|---|
| tool timeout | retry with backoff, then report it |
| invalid arguments | repair the call, do not repeat it |
| missing context | retrieve the specific source, not the whole tree |
| failing check | fix the cause, never the check |
| permission denied | stop and ask; do not route around it |
| contradictory instructions | escalate |
| same failure twice unchanged | stop the loop and report |

Every loop needs a budget: attempts, time, tokens, and the condition that ends it.

## Harness decay

Each component earns its place by the failure it prevents. Review monthly: which failure
still happens, what the component costs, and what breaks if it is removed. Delete what no
longer earns its place. 75 skills is more than anyone remembers, and that is a cost.
