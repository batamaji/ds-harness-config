# Recon requester — build contract

Goal file for `/goal`. It defines the one tool to build: a single-request CLI the agent
uses for every request it makes to a target, with Burp as the handoff for manual testing.
Nothing here is optional; R1-R13 are the contract.

## What gets built

```
skills/recon-requester/
├── SKILL.md                  # when to use, flags, exit codes, Burp handoff, CTF notes
├── scripts/requester.py      # single file, PEP 723 inline deps (curl_cffi), stdlib otherwise
└── tests/                    # pytest + local fixture servers, no network
```

The skill is a local skill in this repository (like `engagement-kickoff`), so `~/.dsh/skills`
picks it up through the existing symlink.

## Interface

```
requester.py get URL [--scope FILE] [--profile P|--profile sweep]
                    [--header K:V ...] [--body FILE] [--allow-write]
                    [--rate N] [--max N] [--timeout N] [--out DIR]
                    [--via-burp [HOST:PORT]] [--emit repeater] [--keep-auth]
requester.py batch FILE [--scope FILE] [--profile P] [--rate N] [--max N] [--out DIR]
                    [--via-burp [HOST:PORT]] [--use-cookies] [--jar FILE] [--keep-auth]
requester.py cookies import FILE --ua STRING
requester.py cookies show
```

Output: one JSON object on stdout, one human line on stderr, exit code for loops.

Exit codes: `0` ok · `2` off-scope or policy refusal · `3` blocked · `4` rate-limited ·
`5` network/transport error · `6` budget exhausted · `7` write method without `--allow-write`.

Verdict values: `ok`, `blocked_cloudflare`, `blocked_akamai`, `blocked_datadome`,
`blocked_imperva`, `blocked_generic`, `rate_limited`, `offscope`, `error`.

JSON record keys: `url`, `method`, `status`, `verdict`, `marker`, `profile`, `ua`,
`redirect_chain`, `elapsed_ms`, `remote_ip`, `body_file`, `record_file`, `verdict_detail`.

## Requirements

- **R1 profiles.** Default `chrome`. `--profile sweep` runs the same request through
  `chrome`, `chrome131`, `firefox144` (or the closest profiles the installed `curl_cffi`
  offers) and returns one record per profile with its verdict.
- **R2 verdicts.** Classify every response before returning it: `cf-mitigated: challenge`
  or `cf-ray` plus a "Just a moment…"/"Attention Required" body → `blocked_cloudflare`;
  `server: AkamaiGHost` or "Reference #" in body → `blocked_akamai`;
  `x-datadome` header on a 403/429, or the DataDome `captcha-delivery` script → `blocked_datadome`;
  "Incapsula incident ID" → `blocked_imperva`; a 403/429 with none of those → `blocked_generic`
  or `rate_limited`; anything else → `ok`. `marker` names the exact signal that matched.
  Never return a challenge page with verdict `ok`.
- **R3 scope.** `--scope` takes one entry per line: exact host, `*.suffix`, or `host:port`;
  IPs and IP:port are valid. With no `--scope`, the target URL's host is the scope, so a
  CTF instance works with no setup and an http-to-https upgrade stays in scope. Any out-of-scope request is refused before
  it is sent (`offscope`, exit 2). Redirects are followed one hop at a time and re-checked;
  a hop leaving scope stops the chain, keeps `redirect_chain` in the record, and reports
  `offscope`.
- **R4 rate and budget.** `--rate N` requests per second per host (default 1), concurrency 1,
  jitter. `--max N` requests per invocation (default 100); on exhaustion, stop with exit 6.
- **R5 methods.** GET, HEAD, OPTIONS only. Any other method without `--allow-write` is
  refused before sending with exit 7.
- **R6 evidence.** Write the JSON record and the body under `--out` (default
  `./recon-out/<host>/`), body capped at 5 MB. Redact `Authorization`, `Cookie`, and
  `Set-Cookie` values in the record and the console output by default; `--keep-auth` opts out.
- **R7 cookies.** `cookies import` stores a browser-solved cookie set (list of
  name/value/domain/path objects) in a JSON file with its User-Agent. `cookies show` prints
  what is stored, with values redacted. Using the set with a different UA or profile is
  refused, because the binding is what makes it valid.
- **R8 Burp.** `--via-burp` sends through an upstream HTTP proxy, default `127.0.0.1:8080`,
  off by default. `--emit repeater` prints, instead of the record, a JSON object with exactly
  the keys `pseudoHeaders`, `headers`, `targetHostname`, `targetPort`, `usesHttps`,
  `requestBody`, ready for the `mcp__burp__create_repeater_tab_http2` tool.
- **R9 CTF and local targets.** Plain `http://`, IP literals, `host:port`, arbitrary `Host`
  header, and no TLS assumptions must all work. No fingerprint logic is required for http,
  and http targets are sent as HTTP/1.1 because a browser never sends an h2c upgrade.
- **R10 no escalation.** No proxy rotation, no challenge solver, no automatic browser
  escalation, no parallel fan-out, no response caching, no retry beyond 429/503 with
  backoff. A `blocked_*` verdict is a report, not an invitation to bypass.
- **R11 tests.** `tests/` starts local fixture servers on EPHEMERAL ports and covers: 200 ok,
  Cloudflare challenge, Akamai, DataDome, Imperva, 429, generic 403, off-scope refusal,
  off-scope redirect, write refusal and `--allow-write` success, budget exhaustion, header
  redaction, cookie UA mismatch, `--via-burp` reaching a recording proxy, `--emit repeater`
  key set, and a plain-http CTF-shaped target.
- **R12 no network in tests.** Fixtures bind `127.0.0.1` only; nothing resolves or connects
  outside the loopback interface.
- **R13 batch.** A URL list (`-` for stdin) runs through one session per scheme with the
  cookie jar, rate limiter, and budget shared across the list; one JSON record per line;
  exit code is the worst verdict; blank lines and `#` comments are skipped; `--profile sweep`
  and `--emit` are refused in batch mode.

## Definition of done

1. All R1-R13 implemented and the files above exist.
2. `uv run --no-project --with pytest --with curl_cffi==0.17.0 pytest skills/recon-requester/tests -q`
   exits 0, collects at least 12 tests, and its full output is in the transcript.
3. `uv run --no-project skills/recon-requester/scripts/requester.py --help` prints the flags
   named in the Interface section, and that output is in the transcript.
4. No test or fixture was weakened, skipped, or edited to pass; no vendored skill and nothing
   under `vendor/` was modified.

## Not in this build

Any bypass feature, browser driving, proxy pools, MCP server, or Burp extension. The
requester reports; the agent decides. Beautiful output, dashboards, and pretty tables are
also out of scope.

## Environment notes

- `curl_cffi` is pinned to `==0.17.0` in the PEP 723 header, per the repository supply-chain
  rule; bump it deliberately when a newer browser profile is needed. The record stores
  `profile` and `client_version` either way.
- WSL2, mirrored networking: `127.0.0.1:8080` reaches Burp on Windows, and Chrome on Windows
  can be driven over CDP by the `agent-browser` skill. The requester itself needs neither.
