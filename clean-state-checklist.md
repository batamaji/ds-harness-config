# Clean State Checklist

Run this before the session ends. A session is finished only when the task passes
verification **and** every box below is true. `./.dsh/accept.sh` checks the mechanical
half; the rest is judgment, and skipping it is how the next session loses its first
half hour.

- [ ] `./init.sh` exits 0 from a clean shell — the startup path works without manual repair.
- [ ] `./verify.sh` exits 0 — the verification path works, and its output is in the transcript.
- [ ] `PROGRESS.md` has a completed entry for this session: what changed, what ran, what evidence.
- [ ] `feature_list.json` matches reality: exactly one feature in progress at most, every `passing` feature has non-empty evidence.
- [ ] `session-handoff.md` is rewritten, not appended.
- [ ] No stale artifacts: nothing half-finished, no debug files, no commented-out config, `.trash/` unchanged.
- [ ] `git status` is clean, and the work is in a commit a reviewer could revert.
