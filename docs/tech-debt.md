# Known gaps

Nothing here is forgotten; each item names what would close it.

| Gap | Why it matters | Unblocks |
|---|---|---|
| No OS sandbox | policy runs inside the loop; full access means no boundary | switch the preset to `workspace-write` — bwrap is installed and the Ghidra path is already moved |
| No live command log | `PostToolUse` is agent-scoped, so the host bridge cannot log tool calls | a native plugin on the session seam, or accept the receipt as the record |
| Stop gate needs an acceptance script | without `.dsh/accept.sh` it is only a nudge | write one per engagement from `templates/accept.sh.example` |
| 75 skills, no pruning rule | catalog noise; "build to delete" | mark niche skills user-invocable only |
| `amass`, `gobuster` absent | two recon gaps | `subfinder` and `ffuf` cover both today |
| Blockchain CTF has no category skill | chain challenges land in `ctf-misc` | only if chain CTFs become real work |
| Bash guards match heredocs | documenting a blocked pattern is itself blocked | match only the first line of a command, or strip heredoc bodies |
