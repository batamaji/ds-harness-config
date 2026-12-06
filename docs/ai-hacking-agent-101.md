# AI Hacking Agent 101 — environment and workflow

Current as of the DSH setup on this machine. Every fact below was verified by a
command, not carried over from an older draft.

## What it is

An agent harness for offensive security work: web bug hunting, code auditing, CTF,
and binary analysis. It runs in WSL, drives tools on both sides of the Windows
boundary, and keeps persistent instructions, skills, and guardrails across sessions.

![Runtime layout](img/architecture.png)

## The environment

| Layer | What runs there |
|---|---|
| **Windows** | Burp Suite Pro — proxy listener `127.0.0.1:8080`, MCP Server extension `127.0.0.1:9876` (SSE at the root, not `/sse`) |
| **WSL** (mirrored networking, so `127.0.0.1` reaches Windows) | DSH web at `127.0.0.1:3080`, the agent, 75 skills across both catalogs, 6 hook commands, 6 MCP servers |
| **Toolchain** | recon (subfinder, httpx, katana, gau, waybackurls, dnsx, naabu), fuzzing (ffuf, arjun, nuclei), web (sqlmap, burp), RE (radare2, Ghidra 12.1.3, jadx, dwarfdump), crypto (sage via venv, RsaCtfTool, crypto-attacks), wordlists (SecLists 2.5 GB at `/opt/SecLists`) |

**MCP servers:** `context7` (library docs), `exa` (web search), `pyghidra` (headless
decompilation), `serena` (LSP symbol navigation), `burp` (28 tools — proxy history,
Repeater, Intruder, scanner issues, Collaborator).

**Skills:** 41 from Trail of Bits, 6 curated third-party, 2 vendored writing skills, 12 written here, plus 12
local CTF skills. Load one from the `/` menu or let the agent pick it up.

## Daily workflow

```
scope + rules of engagement  ->  threat model  ->  goal  ->  run  ->  validate  ->  report
```

![Engagement loop](img/engagement-loop.png)

1. **Scope it.** Copy `RULES_OF_ENGAGEMENT.md` and `THREAT_MODEL.md` into the
   engagement directory and fill both. The threat model is what makes a goal
   converge; the ROE is what keeps you authorized.
2. **Set the target.** Burp: set scope, keep intercept **off** for automated traffic.
3. **Draft the goal.** Ask the agent to write it from the threat model, then have it
   red-team its own draft for easy outs. Arm with `/goal <objective>`.
4. **Run.** `burp-on` routes CLI tools through Burp; `mcp__burp__*` drives Burp
   directly; `ffuf-web-fuzzing` and `wooyun-legacy` carry the web methodology.
5. **Validate before writing anything up.** `fp-check` against the threat model, then
   an independent judge — a fresh subagent that must reproduce it. Both must agree.
6. **Report.** `findings/F-001.md` with file:line, demonstrated preconditions,
   reproduction, impact, fix.

For CTF, skip all of it: `solve-challenge` routes to the category skill, and the
flag is the oracle.

## Guardrails

| Guard | What it does |
|---|---|
| Hooks (PreToolUse) | blocks `rm -rf`, direct push to main, sudo/mkfs/dd/force-push/`\| sh`, `npm` in a pnpm repo, reads of `~/.ssh`, `~/.aws`, `.npmrc`, cloud and wallet paths, and writes to shell rc files |
| Stop hook | one completion challenge per session — evidence-backed claims, nothing deferred as "follow-up" |
| pnpm cooldown | `minimumReleaseAge=1440`, so a freshly published package can't install |
| Telemetry | session telemetry `DISABLED` |

**Not yet in place:** the OS-level sandbox. The session runs `danger-full-access`,
so writes are unrestricted and the hooks are guardrails, not a boundary. Enabling
`workspace-write` requires moving the Ghidra project path inside the workspace first.

## Known gaps

- **Sandbox** — as above. The single biggest one.
- **Audit log** — `PostToolUse` is agent-scoped in DSH and unreachable from the host
  bridge, so command logging is not wired; the session log is the fallback.
- **`amass`, `gobuster`** — the only missing recon tools; `subfinder`/`ffuf` cover it.
- **Ralph loop, agent teams, schedule** — shipped by DSH, all currently off.
- **Blockchain CTF** — no category skill; chain challenges land in `ctf-misc`.

## Quick reference

```bash
burp-on / burp-off / burp-check     # proxy toggle and port check
./verify.sh                         # 24-check health report
./verify.sh --checklist             # the checks only a session can see
/goal <objective>                   # arm a goal; /goal pause | resume
./vendor/sync-skills.sh             # re-vendor ToB skills at the pinned commit
```

A task goes: **say what you want → the agent loads the matching skill → it works →
it validates with a second pass → it reports**. Escalate to a goal only when the work
is bigger than one turn and has a checkable finish line.
