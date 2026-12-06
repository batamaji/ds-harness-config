# Session Handoff

The last thing a session writes, the first thing the next one reads. Rewritten each
session, never appended.

## Verified Now

- `./verify.sh`: 32 passed, 0 failed, 2 warnings (Burp closed). 62 skills on disk, every
  skill frontmatter valid, `global/AGENTS.md` 156/200 lines. `./.dsh/accept.sh` passes.
- `shellcheck` and `shfmt -i 2 -d` clean on `shell/bashrc-additions.sh`.
- The catalog holds 76 loadable skills: 62 in this repo, 12 CTF, 4 from the preset, minus
  the two the model may not invoke (`/merge-dependabot`, `/review-walkthrough`). The three
  hand-vendored skills — `asd-ste100`, `research-paper-writing`, and `academic-paper-review` —
  all appeared in the catalog in-session, which is the proof the vendoring worked.
- `docs/presentation/harness_diagram.py` regenerates `fig-harness.png`; the rendered figure
  was opened and checked — title, four skill lines, four server lines, caption, no overlap.
- Carried from Session 012, not re-run today: with Burp up, the MCP bridge completes its
  handshake, `UnknownIssuer` is gone, and the UI's model listing loads.

## Changed This Session

- `skills/academic-paper-review/` added from `bytedance/deer-flow` at `8bb14fa1`
  (`skills/public/academic-paper-review`, MIT, `ORIGIN` records the path). The review format,
  methodology table, claim/evidence extraction, and literature placement are upstream; the
  output section writes the review beside the paper and hands it over with `present`, and the
  cross-reference now names `research-paper-writing` rather than the absent `deep-research`.
- Counts reconciled across ten files. The tree held four different skill totals (65, 71, 72,
  73) and two server totals (5, 6); the reader's number depended on the file. Every
  current-state claim now says the real total (76 skills after this session's addition) and 6 MCP servers, and the breakdowns add up.
- `docs/ARCHITECTURE.md`: fixed the 6-hooks claim to 5 PreToolUse commands plus the Stop
  gate; the Skills section now accounts for the vendored writing skill; added the
  `tools/llmkit` and `tools/requester-mcp` lines Session 011 left dangling.
- `README.md`: the parity mapping row named four MCP rows when six are installed; a stale
  "all 24 registering — 23 in the catalog" sentence; a new Writing-skill section documenting
  the pin and the update path.
- `shell/bashrc-additions.sh`: added `UV_SYSTEM_CERTS=1` and `NODE_USE_SYSTEM_CA=1`. They
  existed only in `~/.profile`, which is outside the repo, so a fresh machine would have
  lost the Session 012 TLS fix.
- Two writing skills vendored by hand, each MIT with an `ORIGIN`:
  `skills/asd-ste100/` at `d714e5364e16825dbb6fe7194671d6a435e9fb3f` (252 KB, stdlib-only
  linter, no network; use it on text a model parses, not on `PROGRESS.md` or report prose)
  and `skills/research-paper-writing/` at `77e7c2c1ba06f7d71844873147665437a03aac1b`
  (232 KB, 39 files of section guidance; credits Prof. Peng Sida's notes in `ORIGIN`).
- `.gitignore`: `target/`.
- `PROGRESS.md`: Session 013, and a correction to Session 012's rc-guard claim.

## Dangling

- The hackbot report in the vault was corrected this session to 76 skills with the vendored
  count separated from the 12 written in-house (41 Trail of Bits + 6 curated + 3 copied by
  hand = 50 vendored). Its "6 pre-tool hooks" line was not touched: `verify.sh` checks five
  PreToolUse commands plus the Stop gate, so that number needs a decision, not a guess.
- `docs/HARNESS-ASSESSMENT.md` says 72 skills and 132 `AGENTS.md` lines (156 actual). Its
  table is headed "Standing before this session", so it was left as a snapshot. Decide
  whether it is history or a current claim.
- The rc-file guard matches `.profile`, but it only inspects the `write` and `edit` tools.
  A bash write to a startup file still passes. Fix in `deny-dangerous-bash.sh` if it
  matters.
- The two hooks packages exist only in the profile's `package.json`; a recreated `web`
  profile needs them added again, at the version matching dsh.
- `tools/llmkit` is built and installed but not wired into the agent presets.
- While Burp is closed, the Burp bridge logs connection-refused retries.

## Broken Or Unverified

- DeepSeek account lookups fail with or without Burp: `/auth-api/v0/users/current` gets 403
  from DeepSeek's CloudFront with User-Agent `node` and 202 with a browser User-Agent.
  `dsh-deepseek-account-platform` takes `requestHeaders`, so an override is possible; not
  applied, pending a decision. Model listing works.
- Token estimates use 3 chars/token; `tokfetch` caps at 2 MB with no extra gzip handling.

## Next Best Step

- The one action: commit the tree in logical pieces — the MCP rework, the
  `entry-point-analyzer` removal, the count reconciliation, the new skill. Nothing is
  committed since `eead4d2`, so the report, decisions, and this file currently describe
  changes git does not record.
- Behind it: decide the DeepSeek account 403, then wire llmkit into the presets.

## Commands

- Startup: `./init.sh`
- Verification: `./verify.sh` then `./.dsh/accept.sh`
- Commit gate: `prek run --all-files` (also runs automatically from `.git/hooks/pre-commit`)
- Hooks plugin: `dsh plugin --profile web add @deepseek-ai/dsh-hooks-claude-code@<dsh version> @deepseek-ai/dsh-hook-protocol@<dsh version>`
- Build llmkit: `cd tools/llmkit && cargo test && cargo clippy --all-targets -- -D warnings && cargo build --release`
- Install llmkit: `install -m755 tools/llmkit/target/release/{tokread,toklog,tokfetch} ~/.local/bin/`
- Lint agent-facing English: `python3 skills/asd-ste100/scripts/ste-lint.py skills/*/SKILL.md`
- Quick check: `toklog list --limit 5` · `tokread -o 1 PROGRESS.md` · `tokfetch -b 500 https://example.com`
