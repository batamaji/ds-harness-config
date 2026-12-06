# Pipeline hardening — build contract

Goal file for `/goal`. Source of the method: https://blog.detectify.com/best-practices/why-im-building-my-hacking-agent-out-of-tiny-boring-tools/
(Detectify, "Why I'm building my hacking agent out of tiny, boring tools", 2026-11-12).
Audited pipeline: `docs/ai-hacking-agent-101.md` workflow (scope → threat model → goal → run →
validate → report) plus the tool surface it runs on. Evidence of the failures: the 2026-11-24
helloprint session (CF block → improvised inline-python downloader with three bug iterations,
no typed contracts, ad-hoc evidence files; that session needed compaction mid-work).

## Audited weaknesses (each maps to a fix below)

- **W1 untyped tool interfaces.** Tools are learned from SKILL.md prose per session; mistakes
  surface at call time. Blog: define the interface in code (typed MCP), not in prompts.
- **W2 deterministic work done ad-hoc in model context.** Downloading, hashing, and
  manifest-building the 68 bundles was inline Python written in-context (3 iterations of bugs:
  tuple-unpacking, f-string-in-regex, indent). No tool exists for "fetch this URL list as
  files with hashes". Blog: tiny boring tools do the deterministic half.
- **W3 no append-only evidence journal.** Evidence files were hand-named; the only record of
  what the tools sent and returned is the model's narrative. `docs/tech-debt.md` already lists
  "No live command log". Blog: tools write receipts the agent appends to, never rewrites.
- **W4 unbounded stdout.** `get` prints a 20-key JSON record by default; the skill itself says
  "read record_file instead of reprinting" — the tool's default contradicts the skill.
  Blog: output lean, sized to land in a model context as-is.
- **W5 the escalation handoff has no tool surface.** After a `blocked_*` verdict the sequence
  (real browser → save state → import cookies → re-fetch assets) exists only as a paragraph in
  SKILL.md ("opening a browser is the caller's decision"). The caller then improvised. Blog:
  the as-yet-unknown program (the agent) needs the next step to be a tool, not a prose plan.

## Fixes

- **F0 (found in round 1) `--via-burp` was a silent no-op.** `make_session` assigned
  `session.proxies = {...}`, which curl_cffi's Session ignores (verified: constructor
  `proxy=` and request-level `proxy`/`proxies` all bypassed; the `NO_PROXY` env entry
  `127.0.0.1` additionally made libcurl skip the proxy for loopback targets). Fixed by
  passing `proxy=` to the Session constructor and clearing `NOPROXY` on the handle when
  `--via-burp` is set. Pre-existing test `test_via_burp_reaches_the_proxy` (was failing on
  unmodified code) now passes; the whole 36-test suite is green.
- **F1 (→ W2, W5) `bundle` subcommand** in `skills/recon-requester/scripts/requester.py`:
  `bundle URLs| - [--scope] [--profile] [--rate] [--max] [--timeout] [--out] [--via-burp]
  [--use-cookies] [--jar] [--keep-auth]`. Sequential (R10: no fan-out), same scope/rate/budget/
  cookie-jar/UA-binding enforcement as `get`/`batch`, reuses `run_plan` so every URL gets the
  same verdict classification. Writes each body to `--out` under a sanitized path (host +
  urlencoded path, no dot-segments escaping), plus:
  - `<out>/manifest.json` — full rewrite per run, union keyed by url: `url, path, sha256,
    bytes, status, verdict, record_file`. An index, not a receipt.
  - `<out>/journal.jsonl` — append-only receipt line per URL (F2).
  - stdout: one lean JSON line per URL (F4 shape) + the existing stderr summary.
  - `--profile sweep`, `--emit`, `--method` writes, `--body` are refused (it is an asset
    fetcher; GET/HEAD only, no writes).
- **F2 (→ W3) append-only journal.** `get`, `batch`, `bundle` each append one JSON line to
  `<out>/journal.jsonl` per request: `ts` (UTC), `tool`, `url`, `method`, `status`, `verdict`,
  `record_file`, `sha256` (of the stored body), `profile`, `client_version`. Opened append-
  only, written by the tool, never rewritten. Refusals that never send a request are not
  journaled (the journal is a network-receipt log, not a decision log).
- **F3 (→ W4) lean stdout.** New `--brief` flag on `get`/`batch`: stdout is one JSON object
  per record with exactly `url, status, verdict, record_file, body_file` (batch: one such
  object per line; the existing stderr summary stays). Default stays the full record so the
  existing contract (`docs/recon-requester-goal.md` "one JSON object on stdout") and every
  existing test hold unchanged; SKILL.md's run instructions switch to recommending `--brief`
  for agent use.
- **F4 (→ W1) typed MCP contract.** New `tools/requester-mcp/server.py`: PEP 723 (mcp pinned,
  curl_cffi==0.17.0), stdio FastMCP server, four tools with JSON Schema parameters, each a
  thin adapter over the same module functions (import the requester module the way the tests
  do; build the argparse namespace; capture the CLI's JSON stdout as the structured result):
  `request(url, scope?, method?, headers?, profile?, via_burp?, use_cookies?, jar?, rate?,
  max?, out?, brief?)`, `batch(urls, …same… )`, `import_cookies(file, ua, jar?)`,
  `cookies(jar?)`. One source of truth: the CLI is the implementation, the MCP server is the
  typed front door. Registered in `bundle-tob/cordis.patch.yml` as `mcp-requester`
  (`command: uv`, `args: [run, --no-project, /home/sharaf/ds-harness-config/tools/requester-
  mcp/server.py]`), stdio, `failOnStartupError: false`, tools visible as `mcp__requester__*`
  in a new session after the bundle toggle.
- **F5 (→ W5) documented handoff.** SKILL.md gains the concrete ladder with exact commands:
  `blocked_*` → `agent-browser` (open, wait for challenge to clear, `state save ABS.json`) →
  `requester.py cookies import ABS.json --ua '<exact UA from the browser session>'` →
  `requester.py bundle urls.txt --use-cookies --jar <jar>` (or `get --use-cookies`). The
  import already accepts the agent-browser/Playwright state shape (top-level `cookies` list,
  extra fields ignored); a test pins that exact shape as a fixture.
- **F6 report.** `docs/pipeline-hardening.md`: the W1–W5 audit with session evidence, the
  F1–F5 fixes with the exact verification output, the before/after output-shape table, what
  stays out of scope (llmkit Rust tools stay CLI-only for now; the default-record flip is
  deferred to a contract revision), and the live-demo result.

## Tests (all loopback, `127.0.0.1` only — R12)

New files next to `tests/test_requester.py` (the existing file is not modified — the check is
`git diff HEAD -- skills/recon-requester/tests/test_requester.py` is empty):

- `test_bundle.py`: fixture URL list (2–3 routes) → files written with correct bytes;
  `manifest.json` has per-url `sha256` matching an independent hash; out-of-scope URL refused
  before sending (server saw nothing); budget exhaustion leaves remaining URLs unsent with a
  `not_checked` record; `--use-cookies` replays the jar (fixture server sees the cookie);
  `sweep`/`--emit`/write-method refused; `journal.jsonl` gains one line per sent URL and is
  append-only across two runs (second run's lines strictly after the first, first lines
  byte-identical).
- `test_journal.py`: `get` and `batch` each append their line; a refusal (off-scope) appends
  nothing; line count never decreases across reruns.
- `test_brief.py`: `--brief` stdout has exactly the five keys; default stdout still has the
  full record (both parsed from stdout in one run each).
- `test_mcp.py`: spawns `uv run --no-project tools/requester-mcp/server.py` as a subprocess,
  does the raw JSON-RPC stdio handshake (initialize → tools/list → tools/call `request`
  against a loopback fixture → `tools/call import_cookies`), asserts the four tool names,
  the schema keys, and that the `request` result carries `verdict` + `record_file`. No `mcp`
  SDK import inside the test (wire-level, so the contract is what is tested).

## Checks (run each, show output in transcript)

1. `uv run --no-project --with pytest --with curl_cffi==0.17.0 pytest skills/recon-requester/tests -q`
   exits 0; full output shown; test count = existing (26) + new, none skipped/xfail.
2. `git diff HEAD -- skills/recon-requester/tests/test_requester.py` prints nothing.
3. `uv run --no-project skills/recon-requester/scripts/requester.py bundle --help` (and
   `get --help` showing `--brief`) — output shown.
4. One real temp-dir `bundle` run against a local HTTP server — manifest + journal shown.
5. The `test_mcp.py` wire test passing (inside check 1) plus a manual stdio smoke of
   initialize + tools/list — output shown.
6. `plugin_manager set_bundle @local/dsh-tob-config` toggle (disable → enable) returns applied.
7. Live demo, in-scope (Intigriti helloprint program Tier 1 covers `www.helloprint.com/en-
   ie/`; a handful of 1 rps GETs is normal visitor traffic): import
   `/home/sharaf/last/helloprint/evidence/state.json` (ua `Mozilla/5.0 (Windows NT 10.0;
   Win64; x64) ... Chrome/131`), `get https://www.helloprint.com/en-ie/ --use-cookies --brief`,
   then `bundle` with at most 5 of the previously-listed JS URLs. Verdicts reported as
   `ok` or `blocked_*` — either is a valid result; a block is reported, not bypassed (R10).
   `cf_clearance` may be stale; do not attempt to re-solve.
8. `docs/pipeline-hardening.md` written; `PROGRESS.md` session entry; `feature_list.json`
   entry appended (status `passing`, evidence = the commands above);
   `tools/receipt.sh receipts/pipeline-hardening.md` run with Verified/Not-verified filled
   from transcript output only.

## Invariants

- No existing test weakened, skipped, xfailed, or edited; the existing file's diff is empty.
- `vendor/` untouched; R1–R13 behavior intact (the test suite is the proof).
- No network in tests; fixtures bind 127.0.0.1 only.
- No secrets, cookies, or `cf_clearance` values committed to the repo or written into notes;
  the live demo reads the state file, never prints cookie values.
- One outcome in flight: this hardening. No new features beyond F1–F6.
- If a check cannot pass, stop and report the blocker and attempted paths; do not edit a
  check to pass it. Or stop after 25 rounds.
