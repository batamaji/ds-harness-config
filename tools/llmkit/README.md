# llmkit

Standalone Rust CLI tools that replace manual shell pipelines with bounded,
LLM-readable output. Every tool prints at most what its budget allows and a
footer that names exactly what was dropped and how to continue.

## Why

Measured against 60 real DSH session logs (53,134 lines, 127.7 MB
decompressed), the dominant token sinks were:

- `bash` used as a read/aggregate pipeline (3,982 calls, ~9.7 MB of output):
  `cat | head`, `sed -n 'a,bp'`, ad-hoc `python3 -c` JSONL parsing
- whole-file `read` tool calls (avg 8 KB, max 48 KB)
- raw page dumps from `web_fetch` / Exa (avg ~13 KB, unbounded)
- 78 tool results pinned at the ~50 KB harness truncation cap — the model
  sees the cap, not the content

These tools close those sinks. Each output is sized to land in a model context
as-is, and each continuation is addressable: the footer gives the exact
command for the next slice.

## Tools

| tool | replaces | purpose |
|---|---|---|
| `tokread FILE` | `cat \| head`, `sed -n`, unbounded `read` | line-numbered, budget-bounded file read |
| `toklog list` / `toklog session PATH` | ad-hoc `python3 -c` JSONL aggregation | compact reports over DSH session logs |
| `tokfetch URL` | `web_fetch`-style full page dumps | budgeted fetch; HTML→text; error bodies visible |

### tokread

```
tokread [OPTIONS] FILE
  -b, --budget-chars N   output budget in chars (default 12000 ≈ 4000 tokens)
  -l, --budget-lines N   output budget in lines (default 400)
  -o, --offset N         start at 1-based line N
  -t, --tail N           show only the last N lines
  -q, --quiet            no header/footer, bare numbered lines
```

Behavior:

- line numbers are file-absolute, so the model can ask for the exact gap
- the first line is always printed even if it exceeds the budget (truncated
  in place with a marker)
- footer names the omission: `… omitted 483 of 665 window lines`
- refuses binary files (NUL byte in first 8 KiB), directories, and offset 0

### toklog

```
toklog list [PATH]        one line per session, most recent first
toklog session PATH       per-tool usage table + largest results with previews
  --limit N               list rows (default 20)
  --top N                 largest-results rows (default 8)
```

`PATH` may be a session dir, a workspace dir, the sessions root, or a single
`session.v4.jsonl.zstd`. Default root: `~/.dsh/sessions`.

`session` prints per-tool `calls / args / results / avg / p90 / est-tok`
with a TOTAL row, then the largest results (tool, size, 96-char preview) —
the "what filled the context" list. One 19.3 MB session log summarizes to
3 KB.

### tokfetch

```
tokfetch [OPTIONS] URL
  -b, --budget-chars N   output budget (default 12000)
  -f, --from N           continue from char offset N (footer tells you the value)
  -m, --no-markdown      skip HTML→text conversion
  -T, --timeout SECS     per-call timeout (default 20)
  -H, --header "K: V"    extra request header (repeatable)
```

Behavior:

- HTML is converted to plain text (html2text, unlimited width, blank runs
  collapsed); JSON/text pass through
- download capped at 2 MB (footer says so when hit)
- non-2xx responses print the error body to stderr and exit 3 — WAF/bot-block
  pages are still visible, which matters for security work
- only `http`/`https` URLs are accepted

## Exit codes (all tools)

| code | meaning |
|---|---|
| 0 | complete output |
| 4 | truncated but valid — footer carries the continuation |
| 1 | usage or I/O error (nothing useful on stdout) |
| 3 | (tokfetch only) fetch failed — reason on stderr |

`≈ N tokens` estimates use 3 chars/token; treat them as an order of
magnitude, not a count.

## Build

```
cargo build --release      # tokens are the budget; release binaries are small
cargo test                 # 26 tests: window math, budgets, zstd end-to-end
cargo clippy --all-targets --all-features -- -D warnings
```

Release sizes: tokread 324 KB, toklog 868 KB, tokfetch 3.0 MB (LTO, stripped,
panic=abort). Install to `~/.local/bin`.

## Lint policy

Workspace lints follow `skills/rust-standards` (pedantic=warn;
unwrap/panic/todo/dbg denied). Three relaxations, documented in `Cargo.toml`:

- `print_stdout`/`print_stderr` denies are dropped — the entire contract of
  these CLIs is writing a bounded report to stdout
- `allow(clippy::unwrap_used)` is scoped to `#[cfg(test)]` in each crate root
- `module_name_repetitions` and `similar_names` are allowed (pedantic noise)
