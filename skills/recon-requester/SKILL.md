---
name: recon-requester
description: Sends HTTP requests to in-scope targets through a browser-impersonating client and reports whether each response is the real site or a WAF/bot block, with scope, rate, budget, and redacted evidence enforced. Use for requests to a target during recon, web app testing, or a web CTF, when a page looks empty or forbidden, and to hand a request to Burp Repeater.
---

# Recon requester

Every request gets a verdict. A challenge page is reported as a block, never handed back as
the site.

## Constraints — read before running

- Scope is authorization. Never point this at a host the program does not list.
- A `blocked_*` verdict means stop and report. Do not retry it unchanged, and never treat
  the block page as the target's response.
- Write methods need `--allow-write`; use them only when the test requires it.
- `--via-burp` replaces the impersonated fingerprint with Burp's. Use it when logging matters
  more than blending in.
- `--emit repeater` prints request headers unredacted so Burp can replay them; do not paste
  that output into notes.
- This is not a fuzzer, crawler, scanner, or browser: use `ffuf`, `katana`, or
  `agent-browser` for that, and come back here for requests that need a verdict.

## Run

```bash
# one target
uv run --no-project skills/recon-requester/scripts/requester.py get URL --scope scope.txt

# every URL in a list: one session, one rate limit, one budget
uv run --no-project skills/recon-requester/scripts/requester.py batch urls.txt --rate 1

uv run --no-project skills/recon-requester/scripts/requester.py --help   # every flag
```

`batch` reads one URL per line (`-` for stdin), skips blanks and `#` comments, prints one JSON
record per line, and exits with the worst verdict code. The session, cookie jar, rate limiter,
and `--max` budget are shared across the list, so a run cannot exceed its own ceiling.
Sequential on purpose: parallel bursts are a timing signal, so raise `--rate`, not worker
count.

Flags whose semantics are not obvious from the name:

| flag | effect |
|---|---|
| `--scope FILE` | allowlist: `example.com`, `*.example.com`, `host:8443`, IPs. Default: the hosts in the request or list |
| `--profile P` | impersonation profile; `sweep` tries three and reports a verdict per profile (single target only) |
| `--via-burp [HOST:PORT]` | upstream proxy, default `127.0.0.1:8080` |
| `--emit repeater` | print the `mcp__burp__create_repeater_tab_http2` arguments instead of the record |
| `--use-cookies` | replay a browser-solved set; refused unless the User-Agent matches the one it was solved with |
| `--max N` | total requests for the invocation, redirect hops included (default 100) |
| `--out DIR` | evidence directory, default `./recon-out/<host>/` |

## Read the result

Each record carries `verdict`, `status`, `marker` (the exact signal), `profile`,
`client_version`, `redirect_chain`, and `record_file`/`body_file`. Exit codes: `0` ok,
`3` blocked, `4` rate-limited, `2` off-scope or refused, `5` transport error, `6` budget
spent, `7` write refused. `body_truncated` marks the 5 MB cap; read `record_file` instead of
reprinting the record. Every URL in a batch gets a record, including `not_checked` when the
budget ran out; a missing record must never be read as a clean result.

## Burp handoff

`--emit repeater` produces the request for Repeater. `--via-burp` routes through the proxy
when you need history. Burp is for Repeater, Intruder, Collaborator, and extensions, not for
carrying recon traffic.

## Cookie handoff

Solve the challenge once in a real browser, export cookies and headers, then import them:

```bash
uv run --no-project skills/recon-requester/scripts/requester.py cookies import state.json --ua '<exact UA>'
uv run --no-project skills/recon-requester/scripts/requester.py get URL --use-cookies
```

Clearance cookies are bound to the User-Agent that solved them; a mismatch is refused rather
than wasted. Keep the profile's browser family aligned with that UA. The jar is written with
mode `0600`.

## Limits

- Matching TLS and HTTP/2 is one layer. Signal consistency, IP/ASN reputation, timing, and
  repetition still score, and a single flagged layer fails the request.
- `sweep` is a diagnostic: find the profile the target admits, then pin it. Rotating profiles
  per request is itself a signal; this tool never rotates.
- `http://` targets are sent as HTTP/1.1 because a browser never sends an h2c upgrade;
  `https://` keeps the profile's HTTP/2.
- Rate and budget are per invocation. Two agents running two batches can still double the
  load on a host; coordinate them or lower `--rate`. At scale the rate limit, not the
  fingerprint, is what blocks you.
- From WSL the TCP stack is Linux (`p0f 4:47+...`) while the User-Agent claims Windows, so
  the transport matches but the OS layer does not. That is one more inconsistency a target
  can score.
- A single `get` opens a new connection per invocation; `batch` reuses one session per
  scheme. Use batch when many requests go to the same host.
- No solver, proxy pool, browser escalation, or parallelism. A block is a report; opening a
  browser is the caller's decision.

## Tests

```bash
uv run --no-project --with pytest --with curl_cffi==0.17.0 pytest skills/recon-requester/tests -q
```

Loopback fixtures only, no external network.
