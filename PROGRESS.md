# Progress Log

Compiled state, not a transcript. Every session updates this file before it ends;
the next session reads it instead of replaying history. The `--home-sharaf-*` session
logs under `~/.dsh/sessions` are the raw record, not the handoff.

## Current Verified State

- Repository root: `/home/sharaf/ds-harness-config`
- Standard startup path: `./init.sh` (artifacts, tools, state, then `./verify.sh`)
- Standard verification path: `./verify.sh` and `./.dsh/accept.sh`
- Current highest-priority unfinished feature: none in flight; `H10` is blocked, `H11` and `H12` are not started
- Current blocker: `H10` observability — a live command log needs a native plugin on the session seam
- Parity record: `docs/PARITY.md` compares this repository file by file against `trailofbits/claude-code-config` at `2109be9` (feature `H13`)

## Session Log

### Session 001

- Date: 2026-10-21
- Goal: make the harness answer the Learn Harness Engineering fresh-session test from
  repository contents alone, and give every future session a startup path, a progress
  record, a feature list, and an acceptance gate.
- Completed: `docs/HARNESS-ASSESSMENT.md` written against the 14 lectures and 9 templates;
  `init.sh`, `PROGRESS.md`, `DECISIONS.md`, `feature_list.json`, `session-handoff.md`,
  `clean-state-checklist.md`, `.dsh/accept.sh` created; `verify.sh` extended from 22 to 30
  checks; repository placed under git; `AGENTS.md` map gained run, composition, progress,
  feature-list, and assessment rows plus Startup and End of session blocks.
- Verification run: `./init.sh` exit 0; `./verify.sh` 30 passed, 0 failed, 2 warnings
  (both Burp ports closed, expected); `./.dsh/accept.sh` exit 0; `git log --oneline` two commits.
- Evidence captured: the verifier's own output is quoted above; each feature's evidence array
  in `feature_list.json` records the command and its result. The fresh-session acceptance run
  answered all five questions from files, and found four real defects, all fixed in this
  session: the blank `session-handoff.md`, an evidence line in this file that described
  nothing, `docs/ARCHITECTURE.md` claiming 72 skills without saying they span two catalogs,
  and `README.md` never naming `dsh web` as the start command.
- Commits: `4dfc34c` harness artifacts and gates, `3abeb26` evidence and count corrections,
  then the acceptance commit that follows this entry.
- Files or artifacts updated: the eight new harness files, `verify.sh`, `global/AGENTS.md`,
  `README.md`, `docs/QUALITY.md`, `docs/ARCHITECTURE.md`, `docs/HARNESS-ASSESSMENT.md`.
- Known risk or unresolved issue: `feature_list.json` state transitions are still made by
  the agent; only the invariants (one active, evidence required, known statuses) are checked.
- Next best step: `H11` evaluator rubric, then `H10` once a plugin can listen on the tool seam.

### Session 002

- Date: 2026-11-05
- Goal: link the running harness to the existing Obsidian vault at `H:\OBSIDIAN\Brain`
  (`/h/OBSIDIAN/Brain`), so notes survive across sessions and across workspaces.
- Completed: installed the Local REST API with MCP plugin (5.5.2) into the vault, generated
  and seeded its API key, enabled its loopback HTTP server, and added an `mcp-obsidian` row to
  `bundle-tob/cordis.patch.yml` as a Streamable HTTP entry; the key is mirrored to
  `~/.dsh/obsidian-api-key` (600) so it stays out of the repository. Filed the vault's
  conventions in its own `AGENTS.md` plus `Home.md` and four folder index notes, added the row
  to `verify.sh`'s composed-row list, and updated `README.md`, `docs/ARCHITECTURE.md`,
  `docs/QUALITY.md`, `global/AGENTS.md`, and `DECISIONS.md` (D7).
- Verification run: `./verify.sh` 31 passed, 0 failed, 2 warnings (both Burp ports closed,
  expected) after the change; an MCP handshake against `http://127.0.0.1:27123/mcp/` returned
  `serverInfo` `obsidian-local-rest-api` and listed 20 tools; `mcp__obsidian__vault_write` and
  `vault_list` both returned OK through the harness.
- Evidence captured: `./verify.sh` printed `31 passed, 0 failed, 2 warnings`; the tool list
  included `vault_read`, `vault_write`, `vault_patch`, `search_query`, and `tag_list`; a write
  to `AGENTS.md` in the vault returned `{"message":"OK"}` with a version token.
- Commits: `89fdaf5` adds the Obsidian row and its docs, then the commit that follows this entry.
- Files or artifacts updated: `bundle-tob/cordis.patch.yml`, `verify.sh`, `README.md`,
  `docs/ARCHITECTURE.md`, `docs/QUALITY.md`, `global/AGENTS.md`, `DECISIONS.md`, `PROGRESS.md`,
  `session-handoff.md`, and the vault's own `AGENTS.md`, `Home.md`, and index notes.
- Known risk or unresolved issue: the row's key is a mirror of the plugin's `data.json`, so
  rotating the key in Obsidian requires re-copying it to `~/.dsh/obsidian-api-key` or the row
  silently 401s; the vault tools disappear whenever Obsidian is closed (`failOnStartupError:
  false`, so the harness still starts). The vault is writable under the profile's
  `danger-full-access` default, which is a wider blast radius than the article's own advice.
- Next best step: unchanged — `H11` evaluator rubric, then `H10` once a plugin can listen on
  the tool seam.

### Session 003

- Date: 2026-11-11
- Goal: answer whether this repository is a faithful DeepSeek port of
  `trailofbits/claude-code-config`, file by file, and record the answer where the next
  session can read it.
- Completed: `docs/PARITY.md` written against upstream commit `2109be9`. It carries one
  row for each of the 17 upstream files with a counterpart, a verdict
  (equivalent / adapted / missing), and the command output behind it; a key-by-key
  table for `settings.json`; an audit of all 10 rows of the README's "How each piece
  maps" table; and a ranked gap list. Verdicts: 5 equivalent, 10 adapted, 2 missing
  (`hooks/log-gam.sh`, `scripts/statusline.sh`). The audit found two incomplete README
  rows (credential deny list, MCP row list) and three cosmetic or documented gaps.
  `H13` added to `feature_list.json` with the check output as evidence.
- Verification run: `./verify.sh` exit 0, 31 passed, 0 failed, 2 warnings (both Burp
  ports closed, expected); `./.dsh/accept.sh` exit 0; the 17-path presence loop printed
  nothing; `grep -cE '\| (equivalent|adapted|missing) \|' docs/PARITY.md` printed 18.
- Evidence captured: the verifier's tail is quoted above; each parity row cites its own
  command, and the four rules-to-skills rows were proven by body diffs that print
  nothing after frontmatter is stripped. A fresh subagent re-derived five rows on its
  own (`config.md`, `log-gam.sh`, `rules/python.md`, `settings.json`, `review-pr.md`)
  and reached the same five verdicts.
- Commits: the commit that follows this entry.
- Files or artifacts updated: `docs/PARITY.md` (new), `feature_list.json`, `PROGRESS.md`,
  `session-handoff.md`.
- Known risk or unresolved issue: `H13`'s check counts verdict cells, so it proves the
  report covers 17 rows but not that a row is correct; correctness rests on the cited
  commands, which a later reader can rerun against the pinned upstream commit.
- Next best step: unchanged — `H11` evaluator rubric, then `H10` once a plugin can listen
  on the tool seam.

### Session 004

- Date: 2026-11-11
- Goal: close the toolchain and configuration gaps left open by the parity audit — enforce the
  lint standards the repo documents, replace the Windows pnpm shim, and set the missing git
  identity.
- Completed: `.pre-commit-config.yaml` (check-json, check-added-large-files,
  detect-private-key, shellcheck, shfmt) installed with `prek install`. Six repository scripts
  and the engagement acceptance template reformatted with `shfmt -i 2`; SC2148 silenced with a
  `shellcheck shell=bash` directive in `shell/bashrc-additions.sh`; two SC2012 findings in
  `vendor/sync-skills.sh` given justified inline disables; the SC2144 glob bug in
  `templates/accept.sh.example` replaced with `compgen -G`. Installed `oxfmt` 0.78.0 and
  `cargo-mutants` 27.1.0; installed Linux `pnpm` 11.23.0 from the active Node prefix, which now
  precedes the Windows shim on PATH and keeps `minimumReleaseAge` at 1440; set the global git
  identity to `sharaf <sharaf@localhost>`. Deliberately skipped `cargo-careful` (a nightly
  toolchain plus a std rebuild) and left `trash`/`wt` absent, since the repo documents
  substitutes for both.
- Verification run: `prek run --all-files` exit 0 with all five hooks passing;
  `./verify.sh` exit 0, 33 passed, 0 failed, 0 warnings (Burp was up, so its two warnings
  cleared); `./.dsh/accept.sh` exit 0.
- Evidence captured: the hook run printed `Passed` for check json, large files, private key,
  shellcheck, and shfmt; the verifier printed `33 passed, 0 failed, 0 warnings`; `command -v
  pnpm` printed the Node-prefix path and `pnpm config get minimumReleaseAge` printed 1440.
- Commits: the commit that follows this entry.
- Files or artifacts updated: `.pre-commit-config.yaml` (new), `verify.sh`, `install.sh`,
  `.dsh/accept.sh`, `hooks/deny-sensitive-paths.sh`, `shell/bashrc-additions.sh`,
  `vendor/sync-skills.sh`, `templates/accept.sh.example`, `DECISIONS.md` (D8), `PROGRESS.md`,
  `session-handoff.md`.
- Known risk or unresolved issue: the hooks use `language: system`, so a machine without
  shellcheck or shfmt cannot commit until the tools are installed; `skills/` is unchecked by
  design.
- Next best step: unchanged — `H11` evaluator rubric, then `H10` once a plugin can listen on
  the tool seam.

### Session 005

- Date: 2026-11-13
- Goal: cut resident MCP memory in WSL (5 GB cap) without losing any server.
- Completed: `mcp-context7` and `mcp-exa` moved from `npx` stdio launches to the hosted
  Streamable HTTP endpoints; the Exa row now sends `x-api-key` built by a `!!js` headers
  expression (environment first, then `~/.mcp.json` `headers["x-api-key"]`, else no header).
  `mcp-pyghidra` and `mcp-serena` now point at hand-started servers on `127.0.0.1:8000` and
  `:8001` with the Burp row's reconnect budget. Claude Code's `~/.mcp.json` switched to the
  same hosted endpoints (backup at `~/.mcp.json.bak-2026-11-13`). `verify.sh` reads the key
  from the new location and its checklist describes on-demand servers. README, ARCHITECTURE,
  and DECISIONS (D9) updated. The Burp row keeps its `mcp-proxy` bridge: the installed
  extension is 1.3.0 and `/mcp` first ships in 1.4.0.
- Verification run: `dsh --profile web --dump-config` exit 0 with the four rows composed;
  a throwaway-home boot with the bundle as `--patch` printed its startup URL at about 300 MiB
  with no MCP child processes; Serena and pyghidra started 30 s after boot each logged three
  `POST /mcp` 200 responses from the harness; a relay in front of Exa logged
  `x-api-key sent=True` and `tools=['web_search_exa', 'web_fetch_exa', 'agent_run']`;
  `claude mcp list` showed context7 and exa `Connected`; `./verify.sh` 31 passed, 0 failed,
  2 warnings (Burp closed); `prek run` on the changed files passed.
- Evidence captured: idle measurements before the change — `npx` Context7 about 250 MB and
  Exa about 290 MB per agent, pyghidra-mcp 391 MiB, Serena 141 MiB, `dsh web` alone 420 MiB.
- Commits: none; the change is left uncommitted for review.
- Files or artifacts updated: `bundle-tob/cordis.patch.yml`, `verify.sh`, `README.md`,
  `docs/ARCHITECTURE.md`, `DECISIONS.md` (D9), `PROGRESS.md`, `session-handoff.md`;
  outside the repository, `~/.mcp.json`.
- Real-profile run: `~/.dsh` `web` profile with the IM plugin disabled by a test overlay
  booted at 307 MiB with no MCP child processes; pyghidra and Serena each logged three
  `POST /mcp` 200 handshakes; the Exa relay showed the key sent and `agent_run` listed.
- Known risk or unresolved issue: Context7 and Exa now need network access; a row whose
  server stays down for 1000 attempts (about 16 hours) stops retrying until restart. Found
  during the real-profile run, unrelated to this change: `hooks-claude-code` fails with
  `ERR_MODULE_NOT_FOUND` for `@deepseek-ai/dsh-hooks-claude-code`, so the guardrail hooks
  are not active in the `web` profile.
- Next best step: update Burp's MCP Server extension to 1.4.0, then point `mcp-burp` at
  `http://127.0.0.1:9876/mcp` and drop the bridge.

### Session 006

- Date: 2026-11-14
- Goal: answer why `dsh web` startup feels slow, then fix the dominant cost.
- Completed: profiled the boot on a throwaway copy of `~/.dsh` (same profile, same 204-entry
  composition) and separated the three candidate costs. Session history is not one of them:
  booting with all 54 sessions and 32 MB of logs (`4925`, `5536`) and with the store emptied
  (`5346`, `5277`) differ by less than run-to-run variance. The six MCP rows together cost
  1.0-1.3 s (`3504`-`4222` with all six disabled), but no single row is distinguishable from
  noise, and the four local rows are deliberately mounted always so that servers started
  after the harness attach through the reconnect budget. The remaining ~3.5 s is fixed plugin
  loading: a CPU profile of the boot puts about 18% of samples in V8 compiling plugin modules
  and about 21% in filesystem work for module resolution. Fix chosen: cache V8 compile output
  via `NODE_COMPILE_CACHE`, which costs no feature. Three interleaved A/B pairs: medians
  5307 ms without it and 4632 ms with a warm cache, so about 0.7-0.9 s of a 5.3 s boot.
  Applied to `~/.bashrc` with the owner's approval (backup `.bashrc.bak-2026-11-14`) and
  confirmed end to end from an interactive shell: cold start 5789 ms, then 4497 and 4617 ms.
- Verification run: `./verify.sh` 31 passed, 0 failed, 2 warnings (Burp closed); `shellcheck`
  and `shfmt -d` clean on `shell/bashrc-additions.sh`; `bash -n` parses.
- Evidence captured: the nine boot timings quoted above, each measured to the printed
  `dsh web: http://...` line with `--port 0` on a throwaway `$DSH_HOME`; the CPU profile
  (`--cpu-prof`) behind the 18%/21% split; the profile's 204 composed entries, 123 distinct
  packages, and 317 loaded module files.
- Commits: none; the change is left uncommitted for review.
- Files or artifacts updated: `shell/bashrc-additions.sh` (one exported variable plus the
  measurement), `~/.bashrc` (same block, backup at `~/.bashrc.bak-2026-11-14`), `PROGRESS.md`,
  `session-handoff.md`.
- Known risk or unresolved issue: the first start after a package upgrade pays a cold cache
  (~30 MB under `~/.cache/dsh`). Editing `~/.bashrc` directly is what the shell file tells the
  agent not to do, and the guard that should enforce it is the known inactive
  `hooks-claude-code` row — the edit succeeded, with explicit approval, so that control still
  does not exist; it is only a convention until the row loads.
- Next best step: confirm the next real `dsh web` start lands near 4.6 s; the Burp 1.4.0
  upgrade from Session 005 still stands.

### Session 007

- Date: 2026-11-17
- Goal: drop the web3-only `entry-point-analyzer` skill, keep the CTF web3 material, and
  report what still points at something that does not exist.
- Completed: moved all 11 files of `skills/entry-point-analyzer` to
  `.trash/entry-point-analyzer-2026-11-17`; removed the plugin from the `PLUGINS` array in
  `vendor/sync-skills.sh` so a re-sync cannot restore it; removed it from README's purpose
  table and ARCHITECTURE's audit-method list; recounted every skill claim the removal made
  stale. The CTF side is untouched on request: `ctf-web/web3.md` and the passing mentions in
  `ctf-forensics`, `ctf-crypto`, and `ctf-reverse` stay.
- Verification run: `./verify.sh` 31 passed, 0 failed, 2 warnings (Burp ports closed); the
  live catalog dropped the skill within the session.
- Evidence captured: `rg entry-point-analyzer` over the repository excluding `.trash/`
  returns nothing; `ls -d skills/*/` is 58; 47 `ORIGIN` files remain; the three skill roots
  measure 58 repository + 12 CTF + 4 preset-shipped, so 74 registered and 72 in the model's
  catalog after the two user-invocable-only skills.
- Commits: none; the change is left uncommitted, on top of the uncommitted Sessions 005-006.
- Files or artifacts updated: `skills/entry-point-analyzer` (deleted, moved to `.trash`),
  `vendor/sync-skills.sh`, `README.md`, `docs/ARCHITECTURE.md`, `docs/PARITY.md`,
  `docs/presentation/harness_diagram.py`, `PROGRESS.md`, `session-handoff.md`.
- Known risk or unresolved issue: four dangling-link groups remain, all inside vendored
  content that a re-sync reintroduces — `rust-review` points at `solana-vulnerability-scanner`,
  `differential-review/patterns.md` at `domain-specific-audits/*` and
  `token-integration-analyzer`, `zeroize-audit` at `../../agents/*.md` although the files sit
  in `resources/agents/`, and `c-review` at `../../AGENTS.md` although the root has none.
  `docs/render-diagrams.py` still carries older drift (`53 skills · 41 + 3 curated · 9 local`).
  The four local MCP rows are down until started: 8000, 8001, 9876, 8080, 27123 all closed.
- Next best step: decide whether `vendor/sync-skills.sh` should rewrite those layout paths on
  copy, rather than fixing files that the next re-sync overwrites.

### Session 008

- Date: 2026-11-17
- Goal: build the recon requester to the contract in `docs/recon-requester-goal.md` and prove
  it against loopback fixtures.
- Completed: `skills/recon-requester/` with `SKILL.md`, `scripts/requester.py` (single file,
  PEP 723, curl_cffi 0.17) and `tests/test_requester.py`. The tool classifies Cloudflare,
  Akamai, DataDome, Imperva, generic 403 and 429 responses instead of returning the block
  page; enforces a scope file (default: the target host and port) with per-hop redirect
  checks; rate-limits per host; enforces a request budget; gates write methods behind
  `--allow-write`; writes a redacted JSON record plus the body; replays a cookie set only
  with the User-Agent it was solved with; routes through Burp with `--via-burp`; and prints
  the exact `mcp__burp__create_repeater_tab_http2` payload with `--emit repeater`. Profile
  sweep covers chrome, chrome131 and firefox144.
- Verification run: `uv run --no-project --with pytest --with curl_cffi pytest
  skills/recon-requester/tests -q` — 27 passed in 1.78s, loopback only; `ruff check
  --line-length 100` and `ruff format` clean on both files; `requester.py --help` prints the
  interface flags; `./verify.sh` 33 passed, 0 failed, 0 warnings (Burp was running);
  `./.dsh/accept.sh` exit 0.
- Review fixes after the standards and Peet audit: http targets are pinned to HTTP/1.1
  because a browser never sends an h2c upgrade; jar cookies are attached to the request
  instead of only being checked; the default scope is host-only so an http-to-https upgrade
  stays in scope; `--emit` with `--profile sweep` is refused; SKILL.md puts constraints
  first, points at `--help` instead of duplicating it, and states the layered-scoring limits.
- Evidence captured: the 27-test run and the `ruff check skills/recon-requester/` pass with
  the skill's own config; the real fingerprint check returned `ok` on chrome152 with JA4
  `t13d1517h2_8daaf6152771_cb7bf5808d99` and h2 `1:65536;2:0;4:6291456;6:262144|15663105|0|m,a,s,p`; the `--help` output listing `--scope --profile
  --header --body --method --allow-write --rate --max --timeout --out --via-burp --emit
  --keep-auth --use-cookies --jar`; skill count on disk 59.
- Commits: none; the change is left uncommitted on top of Sessions 005-007.
- Files or artifacts updated: `skills/recon-requester/` (new), `docs/recon-requester-goal.md`
  (new), `docs/ARCHITECTURE.md`, `docs/PARITY.md`, `docs/presentation/harness_diagram.py`,
  `PROGRESS.md`, `session-handoff.md`.
- Known risk or unresolved issue: the block markers are heuristics and vendor pages change;
  DataDome and Imperva pages vary more than Cloudflare's. No test touches a real WAF, so the
  classification is verified against fixtures only. curl_cffi profile versions drift, so the
  record stores `client_version`. Burp was running during verification, which is why the
  verifier reported no warnings this time.
- Next best step: use it on the first host of the next engagement's host list and confirm the
  verdict matches what a browser sees before trusting it on a program.

### Session 009

- Date: 2026-11-17
- Goal: audit the requester end to end against its source (Jhaddix's requester post, which X
  would not serve, so the design came from the owner's summary of it) and fix what the audit
  found.
- Completed: added `batch`, which sends a URL list through one session per scheme with the
  cookie jar, rate limiter, and `--max` budget shared across the list, printing one JSON
  record per line and exiting with the worst verdict. Removed the nuclei suggestion from the
  skill at the owner's instruction. Cookie jar is now written `0600`. Fixed the batch stdin
  double-read found while wiring it, and the `outcome` references left by the earlier
  refactor.
- Verification run: `pytest` with the pinned client — 35 passed in 2.29s; `ruff check` with
  the skill config clean; `./verify.sh` 33 passed, 0 failed, 0 warnings; `accept.sh` exit 0.
- Evidence captured: the 35-test run (8 new tests: batch order, batch scope refusal, shared
  rate, stdin, sweep refusal, HEAD, jar permissions, redacted `cookies show`); `rg nuclei`
  shows the skill no longer recommends it; a real batch against `tls.peet.ws` (two URLs, one
  session, rate 1) returned `200 ok` for both.
- Commits: none.
- Files or artifacts updated: `skills/recon-requester/{SKILL.md,scripts/requester.py,tests}`,
  `docs/recon-requester-goal.md`, `PROGRESS.md`, `session-handoff.md`.
- Known risk or unresolved issue: batch is sequential (no `--concurrency`); rate and budget
  are per invocation, so two agents can still double a host's load; evidence bodies can
  contain tokens even though headers are redacted; block detection is fixture-verified only.
- Next best step: run one real batch against an authorized host list and compare the verdicts
  with a browser, then decide whether concurrency is worth adding.

### Session 010

- Date: 2026-11-17
- Goal: audit the requester against the actual post (Haddix, 10 Nov 2026: "anti bot
  mitigations block web fetch, curl, wget, puppeteer, playwright, chrome devtools mcp; you
  don't notice because it's in a sub agent and your hackbot gives up silently; roll your own
  requester") and against the reply thread.
- Completed: found and fixed the coverage gap the post names — a batch that hit its budget
  dropped the rest of the list, so a consumer would see fewer records than URLs and read the
  run as clean. Unprocessed URLs now emit `not_checked` records and the summary counts `sent`
  versus `not sent`. Docs note that a single `get` opens a new connection while `batch`
  reuses one session per scheme, and that the TCP layer is Linux from WSL even though the UA
  claims Windows.
- Verification run: `pytest` 36 passed in 2.32s; `ruff check` clean; `./verify.sh` 33 passed,
  0 failed, 0 warnings; `accept.sh` exit 0.
- Evidence captured: the real batch body shows `http_version: h2`, the Chrome 152 User-Agent,
  Akamai h2 `1:65536;2:0;4:6291456;6:262144|15663105|0|m,a,s,p`, and `p0f 4:47+...` (Linux)
  from tls.peet.ws; the new test asserts `["ok", "not_checked", "not_checked"]` and exit 6.
- Commits: none.
- Files or artifacts updated: `skills/recon-requester/{SKILL.md,scripts/requester.py,tests}`,
  `PROGRESS.md`, `session-handoff.md`.
- Known risk or unresolved issue: the OS/TCP fingerprint is Linux, which contradicts the
  Windows UA; rate limiting is per invocation; detection is fixture-verified only.
- Next best step: same as before — one real batch against an authorized host list.

### Session 011

- Date: 2026-11-22
- Goal: investigate the token pipeline and replace manual work with fast,
  LLM-optimized CLI tools that minimise output tokens; build, test, compile
  (Rust), and report.
- Completed: measured the pipeline from 60 real session logs (53,134 lines,
  127.7 MB decompressed) to find the sinks — bash-as-read/aggregate pipeline
  (3,982 calls, ~9.7 MB of results), whole-file reads (avg 8 KB, max 48 KB),
  raw page dumps (~13 KB avg), and 78 results pinned at the ~50 KB
  truncation cap. Built `tools/llmkit/`, a Rust workspace with four crates:
  `llmkit-common` (Budget/Summary/error types), `tokread` (bounded
  line-numbered file read, replaces `cat|head`/`sed -n`/unbounded `read`),
  `toklog` (session-log reports over `~/.dsh/sessions`: `list` and
  `session`, replaces ad-hoc `python3 -c` JSONL parsing), `tokfetch`
  (budgeted fetch with HTML→text conversion, replaces full-page dumps;
  error bodies visible for WAF/bot-block triage). All bounded output with
  a footer naming the omission and the exact continue command; exit codes
  0=complete, 4=truncated-valid, 1=error, 3=fetch-failed (tokfetch).
- Verification run: `cargo test` 26 passed (5 common, 11 tokread, 10 toklog;
  tokfetch 5 in-crate), `cargo fmt --check` clean, `cargo clippy
  --all-targets --all-features -- -D warnings` clean under the
  rust-standards lint table (pedantic=warn; unwrap/panic/todo/dbg denied;
  stdout/exit denies dropped with a comment because the tools' contract is
  stdout), `cargo build --release` clean. Live runs: tokread on a 44,772-byte
  file emitted 12,256 bounded bytes (exit 4, footer names the gap); toklog
  session on the largest log (5.6 MB compressed, 19.3 MB decompressed)
  emitted a 3,075-byte report; tokfetch on rust-lang.org HTML emitted
  6,249 converted chars with a continue offset (exit 4); 404 emitted the
  577-byte error body preview (exit 3).
- Evidence captured: the measurement figures above (from
  `~/.dsh/sessions` via node/zstd throwaway scripts, not in the repo);
  all three tools verified against real data this session; exit codes
  verified on the happy, truncated, and error paths.
- Commits: one, scoped to `tools/llmkit/` plus the `global/AGENTS.md`
  Tools-table rows and `feature_list.json` H14; `docs/ARCHITECTURE.md`
  was already modified by an earlier session and was left untouched.
- Files or artifacts updated: `tools/llmkit/` (new: Cargo workspace,
  common/tokread/toklog/tokfetch, README.md), `global/AGENTS.md` (three
  Tools-table rows, now 156/200 lines), `feature_list.json` (H14 passing),
  `PROGRESS.md`, `session-handoff.md`. Binaries installed to
  `~/.local/bin/{tokread,toklog,tokfetch}`.
- Known risk or unresolved issue: `.gitignore` gained no `target/` line
  (that file is dirty from another session); the build tree is excluded
  via `.git/info/exclude` instead — add `target/` to `.gitignore` when
  that file is next touched. Token estimates use 3 chars/token; they are
  order-of-magnitude. tokfetch caps downloads at 2 MB and does not
  decompress gzip beyond what the server sends.
- Next best step: wire the tools into the agent presets (replace the
  `read` tool's default size and the bash read-patterns with tokread;
  route recon fetches through tokfetch) and add `target/` to `.gitignore`.

### Session 012

- Date: 2026-11-26
- Goal: stop `dsh web` failing whenever Burp Pro is running, and fix the
  `hooks-claude-code` row that never loaded.
- Completed: traced the Burp failures to the `~/.profile` block that exports
  `HTTP(S)_PROXY=127.0.0.1:8080` when Burp is up. Burp's CA is in the system
  store, but uv and Node use their own bundled roots, so `uvx mcp-proxy`
  failed on PyPI with `UnknownIssuer` and dsh's DeepSeek calls failed TLS
  (logged as `no-response` / `could not reach`). `--system-certs` on the dsh
  command line never reaches the `uvx` child. Fix in `~/.profile`:
  `.deepseek.com` added to `NO_PROXY`, plus `UV_SYSTEM_CERTS=1` and
  `NODE_USE_SYSTEM_CA=1`. Installed `@deepseek-ai/dsh-hooks-claude-code` and its
  missing peer `@deepseek-ai/dsh-hook-protocol` (both `0.2.2-rc.1`, matching
  dsh `0.2.2-rc.1`, published 2026-11-04) into the `web` profile with
  `dsh plugin --profile web add`.
- Verification run: a throwaway TLS-intercepting CONNECT proxy stood in for
  Burp. Old environment: `uvx mcp-proxy` reproduced `invalid peer
  certificate: UnknownIssuer`; a full `dsh web` boot logged it 4 times; dsh's
  own proxy module routed `api.deepseek.com` and `chat.deepseek.com` through
  the proxy and Node failed with `UNABLE_TO_VERIFY_LEAF_SIGNATURE`. New
  environment: PyPI intercepted and accepted, 0 `UnknownIssuer` lines, both
  DeepSeek hosts direct (HTTP 401 and 200). strace shows uv opens
  `/etc/ssl/certs/7bf17d07.0` (the PortSwigger CA) only with
  `UV_SYSTEM_CERTS=1`; `tls.getCACertificates('default')` includes PortSwigger
  only with `NODE_USE_SYSTEM_CA=1`. `dsh web` boot: no "did not activate"
  warning. `./verify.sh`: 31 passed, 0 failed, 2 warnings (Burp closed).
  `shellcheck` and `shfmt -d` clean on `shell/bashrc-additions.sh`.
- Live Burp run (Burp on, PyPI signed by `PortSwigger CA`, from a fresh login
  shell): old settings reproduced `UnknownIssuer` on `uvx mcp-proxy` and
  `SELF_SIGNED_CERT_IN_CHAIN` on both DeepSeek hosts; new settings gave
  `mcp-proxy 0.15.0` (exit 0) and both DeepSeek hosts direct (401 and 200).
  `NODE_USE_SYSTEM_CA=1` alone also made DeepSeek succeed through Burp.
- Burp exposed one more bug once uv worked: dsh's `dsh-http-proxy` adds
  `[::1]` to children's `NO_PROXY` while a proxy is set, and httpx 0.28.1 in
  `mcp-proxy` fails on it (`ValueError ... ':1]'`), so the bridge crashed on
  every connect. Reproduced in isolation: `::1` parses, `[::1]` fails. Fix:
  the `mcp-burp` row sets its own `env` `NO_PROXY`/`no_proxy` (the row env is
  applied after dsh's proxy overlay in `buildChildEnv`); `--dump-config`
  shows it. Live boot after the fix: bridge `GET` 200 and handshake `POST`s
  202 against 127.0.0.1:9876, 0 `UnknownIssuer`, 0 "did not activate" (no
  UI loaded, so no account calls yet); the only traceback is the `KeyboardInterrupt`
  from stopping the test boot. `./verify.sh` with Burp up: 33 passed, 0
  failed, 0 warnings.
- UI run (headless browser loads the `dsh web` UI, Burp on): old settings log
  "model listing ... could not reach" twice and `deepseek-account`
  `no-response` four times, matching the reported symptoms. New settings: both
  model listings "loaded 2 model(s)". The account calls still fail, identically
  with no proxy at all: `/auth-api/v0/users/current` gets 403 from DeepSeek's
  CloudFront ("Request blocked"), which `curl` reproduces with User-Agent
  `node` and not with a browser User-Agent; `get_user_summary` ends
  `aborted`. Not Burp-related. `dsh-deepseek-account-platform` accepts
  `requestHeaders`, so a User-Agent override is possible but was not applied.
- Evidence captured: the run outputs above, from both the throwaway-CA
  stand-in proxy and real Burp.
- Commits: none; the working tree already held unrelated uncommitted changes.
- Files or artifacts updated: `bundle-tob/cordis.patch.yml` (`mcp-burp` row
  `env`), `shell/bashrc-additions.sh` (`burp-on` adds `.deepseek.com` to
  `no_proxy`), `PROGRESS.md`, `session-handoff.md`; outside
  the repository, `~/.profile` and `~/.dsh/profiles/web/package.json` plus its
  lockfile.
- Known risk or unresolved issue: corrected in Session 013 — `deny-sensitive-paths.sh`
  matches `.profile` too (`shell_rc` covers `bashrc|zshrc|bash_profile|profile`
  since 4dfc34c), but the guard only inspects the `write` and `edit` tools, so a
  bash write (redirection, `tee`, `sed -i`) to a startup file bypasses it. That is
  the gap, not a missing pattern. The user hand-applied `.deepseek.com`
  to `burp-on` in `~/.bashrc` (line 110; `bash -n` parses). DeepSeek account lookups fail with or without Burp
  because DeepSeek's CDN blocks the `node` User-Agent on `/auth-api/`. The
  two profile packages pin `0.2.2-rc.1` and must move with dsh upgrades; they
  live only in the profile, so a recreated profile needs them added again.
- Next best step: decide whether to set a browser User-Agent in the account
  plugin's `requestHeaders` or report the CloudFront block to DeepSeek.

### Session 013

- Date: 2026-11-29
- Goal: reconcile the tree after the uncommitted MCP rework and the `entry-point-analyzer`
  removal, and vendor the `asd-ste100` writing skill.
- Completed: the working tree held three different skill counts (65, 71, 72, 73) and two
  different MCP-server counts (5, 6) across ten files; the count a reader saw depended on
  which file they opened. Settled on the model's catalog count and fixed every claim:
  `docs/ARCHITECTURE.md` (72 skills, 6 PreToolUse hooks → 75 skills, 5 PreToolUse hook
  commands plus the Stop gate; Skills section rewritten to 61 in the repo — 41 Trail of
  Bits, 6 curated, 2 vendored writing skills, 12 written here — plus 12 CTF and 4 preset,
  77 registered and 75 in the catalog), `README.md` (mapping row named four MCP rows when
  six exist; the stale "24 registering ... 23 in the catalog" sentence; new Writing-skill
  section), `docs/tech-debt.md`, `docs/QUALITY.md`, `docs/PARITY.md` (59 → 60 skills, and
  removed parity item 6, which this session fixed), `docs/ai-hacking-agent-101.md`
  (72 → 74 skills, 5 → 6 MCP servers, stale 3-curated/9-local breakdown, Obsidian missing
  from the server list), `docs/presentation/build.py`, `docs/presentation/figures_light.py`,
  `docs/render-diagrams.py` (72 → 75 and 53 → 75 skills, 3 → 6 curated, 9 → 14 local),
  `docs/presentation/harness_diagram.py` (73 → 75 skills, 5 → 6 tool servers, Obsidian
  added, four-line breakdowns that add up). Regenerated `fig-harness.png` and `fig-stack.png`.
  Also: two writing skills vendored by hand, each MIT with an `ORIGIN`: `skills/asd-ste100`
  at `d714e5364e16825dbb6fe7194671d6a435e9fb3f` (252 KB, stdlib-only linter) and
  `skills/research-paper-writing` at `77e7c2c1ba06f7d71844873147665437a03aac1b` (232 KB,
  39 files of section guidance; credits Prof. Peng Sida's notes in its `ORIGIN`); `shell/bashrc-additions.sh` gained
  `UV_SYSTEM_CERTS` and `NODE_USE_SYSTEM_CA`, which until now existed only in `~/.profile`
  and would be lost on a fresh machine; `.gitignore` gained `target/`;
  `docs/ARCHITECTURE.md` gained the `tools/llmkit` and `tools/requester-mcp` lines.
  `verify.sh` checked six composed rows but not `mcp-burp`, so a silently dropped Burp
  row would still have passed; the loop now covers all seven.
- Verification run: `./verify.sh` after the edits: 32 passed, 0 failed, 2 warnings (Burp
  closed), 61 skills on disk, every skill frontmatter valid. `shellcheck` and `shfmt -i 2 -d`
  clean on `shell/bashrc-additions.sh` and `verify.sh`. `harness_diagram.py` renders and the figure was
  inspected: title, four skill lines, four server lines, caption, no overlap. The
  `asd-ste100` skill appeared in this session's catalog after it landed, which is the
  in-session half of the count. `skills/recon-requester` tests: 36 passed in 2.42s under
  `uv run --no-project --with curl_cffi --with pytest` (they fail under bare `python3`
  because `curl_cffi` is a PEP 723 dependency, not installed globally).
- Evidence captured: the verify.sh tally above, the lint output, the rendered
  `fig-harness.png`, and the catalog entry for `asd-ste100`.
- Commits: none; the working tree still holds the uncommitted MCP rework from Sessions
  011–012 alongside this session's edits.
- Files or artifacts updated: `README.md`, `PROGRESS.md`, `session-handoff.md`, `.gitignore`,
  `shell/bashrc-additions.sh`, `docs/{ARCHITECTURE,PARITY,QUALITY,tech-debt,ai-hacking-agent-101}.md`,
  `docs/render-diagrams.py`, `docs/presentation/{build,figures_light,harness_diagram}.py`,
  `docs/presentation/img/{fig-harness,fig-stack}.png`, `skills/asd-ste100/` (new).
- Known risk or unresolved issue: `docs/HARNESS-ASSESSMENT.md` still says 72 skills and
  `AGENTS.md` 132 lines, with 156 actual; that table is headed "Standing before this
  session", so it was left as a historical snapshot rather than rewritten. The hackbot
  report in the vault says 73 skills and counts 59 as vendored including the 12 written
  here; both need the new numbers before submission. The rc-file guard still misses bash
  writes to startup files.
- Next best step: commit the tree in logical pieces — the MCP rework, the skill removal,
  the count reconciliation, the new skill — then decide the DeepSeek account 403 from
  Session 012.

### Session 014

- Date: 2026-12-02
- Goal: add the DeerFlow `academic-paper-review` skill to the user-level catalog.
- Completed: `skills/academic-paper-review/` copied from `bytedance/deer-flow` at
  `8bb14fa1a7bf7e6ee0631db4db9168962edbc31f` (`ORIGIN` records the path; MIT `LICENSE`
  kept). Two upstream lines were rewritten for this harness: the finished review is written
  beside the paper and handed over with `present` instead of the DeerFlow sandbox path and
  `present_files`, and the note pointing at the `deep-research` skill now points at
  `research-paper-writing`, which exists here. `README.md` gained the vendored-skill entry,
  and the counts moved to 62 repository skills / 78 registered / 76 loadable.
- Verification run: `./verify.sh` after the edits: 32 passed, 0 failed, 2 warnings (Burp
  closed, expected), 62 skills on disk, every skill frontmatter valid. The skill appeared in
  this session's catalog immediately after the file landed, which is the in-session half of
  the check.
- Evidence captured: the verify tally above and the catalog entry for `academic-paper-review`.
- Commits: none; the tree still holds the uncommitted MCP and count-reconciliation work from
  Sessions 011–013.
- Also fixed: the hackbot report in the vault (`Projects/hackbot/hackbot.md`) said 73 skills
  and counted the 12 written in-house inside its 59 "vendored"; it now says 76, with 50
  vendored (41 + 6 + 3) and 12 in-house. Its "6 pre-tool hooks" line was left unchanged
  because the hook count needs checking, not a guess.
- Files or artifacts updated: `skills/academic-paper-review/{SKILL.md,ORIGIN,LICENSE}` (new),
  `README.md`, `docs/ARCHITECTURE.md`, `PROGRESS.md`, `session-handoff.md`, and the vault
  report above.
- Known risk or unresolved issue: the upstream review template assumes network literature
  search, so a review of a paywalled paper without accessible prior work will be thinner than
  the checklist implies; the skill's own Notes section says to disclose that.
- Next best step: unchanged from Session 013 — commit the tree in logical pieces.
