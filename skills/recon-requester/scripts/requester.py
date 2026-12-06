#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = ["curl_cffi==0.17.0"]
# ///
"""Send HTTP requests to in-scope targets and report what came back.

The point of this tool is the verdict, not the fetch: a WAF challenge page is
reported as a block, never handed back as if it were the site. Scope, rate,
budget, and evidence are enforced here rather than left to the caller, and a
batch shares one session, cookie jar, limiter, and budget.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import re
import shutil
import sys
import time
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import curl_cffi
from curl_cffi import requests
from curl_cffi.const import CurlHttpVersion, CurlOpt
from curl_cffi.requests import BrowserType

CAP = 5 * 1024 * 1024
MAX_REDIRECTS = 5
READ_METHODS = {"GET", "HEAD", "OPTIONS"}
STATUS_BAD_REQUEST = 400
STATUS_FORBIDDEN = 403
STATUS_TOO_MANY_REQUESTS = 429
SENSITIVE_HEADERS = {"authorization", "cookie", "proxy-authorization", "set-cookie", "x-api-key"}

EXIT_OK = 0
EXIT_POLICY = 2
EXIT_BLOCKED = 3
EXIT_RATE = 4
EXIT_NET = 5
EXIT_BUDGET = 6
EXIT_WRITE = 7

VERDICT_EXITS = {
    "ok": EXIT_OK,
    "offscope": EXIT_POLICY,
    "blocked_cloudflare": EXIT_BLOCKED,
    "blocked_akamai": EXIT_BLOCKED,
    "blocked_datadome": EXIT_BLOCKED,
    "blocked_imperva": EXIT_BLOCKED,
    "blocked_generic": EXIT_BLOCKED,
    "rate_limited": EXIT_RATE,
    "error": EXIT_NET,
}

DEFAULT_PROFILES = ("chrome", "chrome131", "firefox144")


# --------------------------------------------------------------------------- scope


@dataclass(frozen=True)
class Scope:
    """One scope entry: a host, optionally a port, optionally a wildcard."""

    host: str
    port: int | None = None
    wildcard: bool = False


def normalize_host(host: str) -> str:
    """Lowercase a hostname and drop the trailing root dot."""
    return host.rstrip(".").lower()


def default_port(url: str) -> int:
    """Return the port a URL connects to, inferring it from the scheme."""
    parsed = urlparse(url)
    if parsed.port:
        return parsed.port
    return 443 if parsed.scheme == "https" else 80


def parse_scope_entry(entry: str) -> Scope:
    """Parse one scope line such as `example.com`, `*.example.com`, or `host:8443`."""
    entry = entry.strip()
    wildcard = entry.startswith("*.")
    if wildcard:
        entry = entry[2:]
    host, _, port_text = entry.rpartition(":")
    if not host or not port_text.isdigit():
        return Scope(normalize_host(entry), None, wildcard)
    return Scope(normalize_host(host), int(port_text), wildcard)


def load_scope(path: str | None) -> list[Scope]:
    """Read a scope file, ignoring blanks and `#` comments."""
    if path is None:
        return []
    entries = []
    for raw in Path(path).read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if line and not line.startswith("#"):
            entries.append(parse_scope_entry(line))
    return entries


def in_scope(entries: list[Scope], url: str) -> bool:
    """Return True when the URL matches at least one scope entry."""
    host = normalize_host(urlparse(url).hostname or "")
    port = default_port(url)
    for entry in entries:
        if entry.port is not None and entry.port != port:
            continue
        if entry.wildcard:
            if host.endswith("." + entry.host):
                return True
        elif host == entry.host:
            return True
    return False


# ---------------------------------------------------------------------- detection


def _cloudflare(low: dict[str, str], text: str, _status: int) -> tuple[str, str, str] | None:
    """Detect a Cloudflare challenge page."""
    if "cf-mitigated" in low:
        return "blocked_cloudflare", "cf-mitigated", f"cf-mitigated: {low['cf-mitigated']}"
    if any(m in text for m in ("just a moment", "attention required", "challenge-platform")):
        return "blocked_cloudflare", "challenge page", "Cloudflare challenge body"
    return None


def _akamai(low: dict[str, str], text: str, status: int) -> tuple[str, str, str] | None:
    """Detect an Akamai block page."""
    if re.search(r"reference #\d", text):
        return "blocked_akamai", "akamai reference", "Akamai error page"
    server = low.get("server", "").lower()
    if server.startswith("akamaighost") and status in (STATUS_FORBIDDEN, STATUS_TOO_MANY_REQUESTS):
        return "blocked_akamai", "akamai server", "Akamai Bot Manager"
    return None


def _datadome(low: dict[str, str], text: str, status: int) -> tuple[str, str, str] | None:
    """Detect a DataDome challenge."""
    if "captcha-delivery" in text:
        return "blocked_datadome", "captcha-delivery", "DataDome challenge script"
    if "x-datadome" in low and status >= STATUS_BAD_REQUEST:
        return "blocked_datadome", "x-datadome", f"x-datadome: {low['x-datadome']}"
    return None


def _imperva(_low: dict[str, str], text: str, _status: int) -> tuple[str, str, str] | None:
    """Detect an Imperva block page."""
    if "incapsula incident id" in text:
        return "blocked_imperva", "incapsula incident", "Imperva block page"
    return None


def _status_only(status: int) -> tuple[str, str, str]:
    """Classify a response that carried no vendor marker."""
    if status == STATUS_TOO_MANY_REQUESTS:
        return "rate_limited", "status 429", "HTTP 429"
    if status == STATUS_FORBIDDEN:
        return "blocked_generic", "status 403", "HTTP 403 without a known marker"
    return "ok", "", ""


def classify(status: int, headers: dict[str, str], body: bytes) -> tuple[str, str, str]:
    """Map a response to (verdict, marker, detail).

    Order matters: vendor markers are checked before bare status codes so a
    Cloudflare interstitial is never mistaken for a plain 403.
    """
    low = {k.lower(): v for k, v in headers.items()}
    text = body[:200_000].decode("utf-8", "replace").lower()
    for check in (_cloudflare, _akamai, _datadome, _imperva):
        found = check(low, text, status)
        if found is not None:
            return found
    return _status_only(status)


def redact(headers: dict[str, str]) -> dict[str, str]:
    """Replace sensitive header values with a placeholder."""
    return {k: ("[REDACTED]" if k.lower() in SENSITIVE_HEADERS else v) for k, v in headers.items()}


# ---------------------------------------------------------------------- transport


@dataclass
class Budget:
    """Count down the remaining requests in this invocation."""

    remaining: int

    def take(self) -> bool:
        """Consume one request, returning False when the budget is spent."""
        if self.remaining <= 0:
            return False
        self.remaining -= 1
        return True


@dataclass
class RateLimiter:
    """Enforce a maximum requests-per-second rate per host."""

    rate: float
    last: dict[str, float] = field(default_factory=dict)

    def wait(self, host: str) -> None:
        """Sleep long enough that the next request respects the rate."""
        if self.rate <= 0:
            return
        interval = 1.0 / self.rate
        now = time.monotonic()
        previous = self.last.get(host)
        if previous is not None:
            sleep_for = interval - (now - previous) + random.uniform(0, interval * 0.2)
            if sleep_for > 0:
                time.sleep(sleep_for)
        self.last[host] = time.monotonic()


def header_value(headers: dict[str, str], name: str) -> str:
    """Case-insensitive lookup of one header value."""
    for key, value in headers.items():
        if key.lower() == name.lower():
            return value
    return ""


def available_profiles() -> list[str]:
    """Return every impersonation profile the installed curl_cffi knows."""
    return [m for m in dir(BrowserType) if not m.startswith("_")]


def resolve_profile(requested: str) -> tuple[str, str]:
    """Resolve a requested profile to one the library has, with a note if substituted."""
    known = available_profiles()
    if requested in known:
        return requested, ""
    family = "firefox" if requested.lower().startswith("firefox") else "chrome"
    candidates = [p for p in known if p.startswith(family)]
    if not candidates:
        return "chrome", f"profile {requested!r} unavailable; using chrome"
    best = max(candidates, key=lambda p: int(re.sub(r"\D", "", p) or 0))
    return best, f"profile {requested!r} unavailable; using {best!r}"


@dataclass
class Outcome:
    """One request attempt, before evidence is written."""

    url: str
    method: str
    status: int | None
    verdict: str
    marker: str
    detail: str
    elapsed_ms: int
    remote_ip: str
    ua: str
    ua_source: str
    profile: str
    body: bytes
    headers: dict[str, str]
    chain: list[dict[str, Any]]
    forced_exit: int | None = None


def make_session(
    profile: str,
    via_burp: str | None,
    scheme: str,
    cookies: list[dict[str, Any]] | None = None,
) -> requests.Session:
    """Create an impersonating session, optionally carrying cookies and routed through Burp.

    A browser never sends an h2c upgrade over plain HTTP, so http targets are
    pinned to HTTP/1.1; https keeps the profile's HTTP/2 behaviour.

    The proxy is set on the curl handle, not on a ``proxies`` dict: curl_cffi's
    ``Session.proxies`` attribute is ignored by the underlying libcurl call, so
    assigning it routes nothing. Passing ``proxy=`` to the Session constructor
    is the supported path. When a proxy is requested we also clear ``NOPROXY``
    on the handle, because an ambient ``NO_PROXY`` env entry (e.g. 127.0.0.1)
    would otherwise let libcurl silently skip the proxy for loopback targets —
    and an explicit ``--via-burp`` means "route this through the proxy".
    """
    kwargs: dict[str, Any] = {"impersonate": profile}
    if via_burp:
        kwargs["proxy"] = f"http://{via_burp}"
    session = requests.Session(**kwargs)
    if scheme == "http":
        session.http_version = CurlHttpVersion.V1_1
    for cookie in cookies or []:
        try:
            session.cookies.set(
                str(cookie["name"]),
                str(cookie["value"]),
                domain=str(cookie.get("domain") or ""),
                path=str(cookie.get("path") or "/"),
            )
        except (KeyError, TypeError):
            continue
    if via_burp:
        session.curl.setopt(CurlOpt.NOPROXY, "")
    return session


def read_body(response: requests.Response, cap: int = CAP) -> tuple[bytes, bool]:
    """Read at most `cap` bytes from a streaming response."""
    chunks: list[bytes] = []
    total = 0
    truncated = False
    for chunk in response.iter_content():
        if not chunk:
            continue
        chunks.append(chunk)
        total += len(chunk)
        if total >= cap:
            truncated = True
            break
    return b"".join(chunks)[:cap], truncated


@dataclass
class RequestPlan:
    """Everything one request needs; keeps the runner's signature small."""

    url: str
    method: str
    headers: dict[str, str]
    body: bytes | None
    scope: list[Scope]
    profile: str
    via_burp: str | None
    timeout: float
    emit: str | None
    keep_auth: bool
    out: str | None
    ua: str
    ua_source: str


def run_plan(
    plan: RequestPlan,
    budget: Budget,
    limiter: RateLimiter,
    session: requests.Session,
) -> Outcome:
    """Send the request, following in-scope redirects, and classify the result."""
    chain: list[dict[str, Any]] = []
    current = plan.url
    status: int | None = None
    verdict, marker, detail = "error", "", ""
    elapsed = 0
    remote_ip = ""
    body = b""
    headers: dict[str, str] = {}

    for hop in range(MAX_REDIRECTS + 1):
        if not budget.take():
            return Outcome(
                url=current,
                method=plan.method,
                status=status,
                verdict="error",
                marker="",
                detail="request budget exhausted",
                elapsed_ms=elapsed,
                remote_ip=remote_ip,
                ua=plan.ua,
                ua_source=plan.ua_source,
                profile=plan.profile,
                body=body,
                headers=headers,
                chain=chain,
                forced_exit=EXIT_BUDGET,
            )
        host = normalize_host(urlparse(current).hostname or "")
        limiter.wait(host)
        started = time.perf_counter()
        try:
            response = session.request(
                plan.method,
                current,
                headers=plan.headers or None,
                data=plan.body,
                allow_redirects=False,
                stream=True,
                timeout=plan.timeout,
            )
        except Exception as error:  # transport failures are reported, not raised
            return Outcome(
                url=current,
                method=plan.method,
                status=None,
                verdict="error",
                marker="",
                detail=f"{type(error).__name__}: {error}",
                elapsed_ms=int((time.perf_counter() - started) * 1000),
                remote_ip="",
                ua=plan.ua,
                ua_source=plan.ua_source,
                profile=plan.profile,
                body=b"",
                headers={},
                chain=chain,
            )
        elapsed = int((time.perf_counter() - started) * 1000)
        status = response.status_code
        headers = dict(response.headers)
        body, _truncated = read_body(response)
        remote_ip = getattr(response, "primary_ip", "") or ""
        verdict, marker, detail = classify(status, headers, body)
        chain.append({"url": current, "status": status, "verdict": verdict})

        location = header_value(headers, "location")
        is_redirect = status in (301, 302, 303, 307, 308) and location
        if not is_redirect or hop == MAX_REDIRECTS:
            break
        nxt = urljoin(current, location)
        if not in_scope(plan.scope, nxt):
            return Outcome(
                url=current,
                method=plan.method,
                status=status,
                verdict="offscope",
                marker="offscope redirect",
                detail=f"redirect left scope: {nxt}",
                elapsed_ms=elapsed,
                remote_ip=remote_ip,
                ua=plan.ua,
                ua_source=plan.ua_source,
                profile=plan.profile,
                body=body,
                headers=headers,
                chain=chain,
            )
        current = nxt

    return Outcome(
        url=current,
        method=plan.method,
        status=status,
        verdict=verdict,
        marker=marker,
        detail=detail,
        elapsed_ms=elapsed,
        remote_ip=remote_ip,
        ua=plan.ua,
        ua_source=plan.ua_source,
        profile=plan.profile,
        body=body,
        headers=headers,
        chain=chain,
    )


# ----------------------------------------------------------------------- evidence


def state_dir() -> Path:
    """Where the cookie jar lives by default."""
    base = os.environ.get("XDG_STATE_HOME") or str(Path.home() / ".local" / "state")
    return Path(base) / "recon-requester"


def jar_path(explicit: str | None) -> Path:
    """Resolve the cookie jar path."""
    return Path(explicit) if explicit else state_dir() / "cookies.json"


def load_jar(explicit: str | None) -> dict[str, Any] | None:
    """Read the stored cookie set, if any."""
    path = jar_path(explicit)
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def evidence_dir(out: str | None, url: str) -> Path:
    """The directory a URL's evidence lands in."""
    host = normalize_host(urlparse(url).hostname or "unknown")
    return Path(out) if out else Path("recon-out") / host


def write_evidence(plan: RequestPlan, outcome: Outcome, profile_note: str) -> dict[str, Any]:
    """Write the JSON record and the response body, then return the record."""
    parsed = urlparse(outcome.url)
    outdir = evidence_dir(plan.out, outcome.url)
    outdir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    slug = re.sub(r"[^a-z0-9]+", "-", (parsed.path or "/").lower()).strip("-") or "root"
    base = f"{stamp}-{slug}-{random.randrange(16**4):04x}"
    body_file = outdir / f"{base}.body"
    body_file.write_bytes(outcome.body)
    record_file = outdir / f"{base}.json"
    record: dict[str, Any] = {
        "url": outcome.url,
        "method": outcome.method,
        "status": outcome.status,
        "verdict": outcome.verdict,
        "marker": outcome.marker,
        "verdict_detail": outcome.detail,
        "profile": outcome.profile,
        "client_version": getattr(curl_cffi, "__version__", ""),
        "ua": outcome.ua,
        "ua_source": outcome.ua_source,
        "redirect_chain": outcome.chain,
        "elapsed_ms": outcome.elapsed_ms,
        "remote_ip": outcome.remote_ip,
        "headers": outcome.headers if plan.keep_auth else redact(outcome.headers),
        "request_headers": plan.headers if plan.keep_auth else redact(plan.headers),
        "body_file": str(body_file),
        "body_truncated": len(outcome.body) >= CAP,
        "record_file": str(record_file),
    }
    if profile_note:
        record["profile_note"] = profile_note
    record_file.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    return record


def sha256_of_file(path: Path) -> str:
    """Hash a file's bytes in chunks."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def append_journal(out: str | None, url: str, record: dict[str, Any]) -> None:
    """Append one network receipt to the run's append-only journal.

    Only requests that were actually sent are journaled; refusals never reach
    this point. The file is opened in append mode and never rewritten.
    """
    entry = {
        "ts": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "tool": "requester",
        "url": record.get("url"),
        "method": record.get("method"),
        "status": record.get("status"),
        "verdict": record.get("verdict"),
        "profile": record.get("profile"),
        "client_version": record.get("client_version"),
        "sha256": sha256_of_file(Path(record["body_file"])) if record.get("body_file") else None,
        "record_file": record.get("record_file"),
    }
    journal = evidence_dir(out, url) / "journal.jsonl"
    with journal.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry) + "\n")


def brief_record(record: dict[str, Any]) -> dict[str, Any]:
    """The lean form of a record: the fields an agent needs to act."""
    keys = ("url", "status", "verdict", "record_file", "body_file")
    return {key: record.get(key) for key in keys}


def repeater_payload(plan: RequestPlan) -> dict[str, Any]:
    """Shape the request for mcp__burp__create_repeater_tab_http2."""
    parsed = urlparse(plan.url)
    https = parsed.scheme == "https"
    port = parsed.port or (443 if https else 80)
    path = parsed.path or "/"
    if parsed.query:
        path += "?" + parsed.query
    body_text = (plan.body or b"").decode("utf-8", "replace")
    return {
        "pseudoHeaders": {
            ":method": plan.method,
            ":authority": parsed.hostname or "",
            ":scheme": parsed.scheme,
            ":path": path,
        },
        "headers": dict(plan.headers),
        "targetHostname": parsed.hostname or "",
        "targetPort": port,
        "usesHttps": https,
        "requestBody": body_text,
    }


# ---------------------------------------------------------------------------- CLI


BRIEF_HELP = "print only url/status/verdict/record_file/body_file"


def add_get_parser(sub: argparse._SubParsersAction) -> None:
    """Register the `get` subcommand."""
    get = sub.add_parser("get", help="send one request (GET unless --method says otherwise)")
    get.add_argument("url")
    get.add_argument("--method", default="GET")
    get.add_argument("--scope", default=None)
    get.add_argument("--profile", default="chrome")
    get.add_argument("--header", action="append", default=[], dest="headers")
    get.add_argument("--body", default=None)
    get.add_argument("--allow-write", action="store_true")
    get.add_argument("--rate", type=float, default=1.0)
    get.add_argument("--max", type=int, default=100, dest="budget")
    get.add_argument("--timeout", type=float, default=20.0)
    get.add_argument("--out", default=None)
    get.add_argument("--via-burp", nargs="?", const="127.0.0.1:8080", default=None)
    get.add_argument("--emit", choices=["repeater"], default=None)
    get.add_argument("--keep-auth", action="store_true")
    get.add_argument("--use-cookies", action="store_true")
    get.add_argument("--jar", default=None)
    get.add_argument("--brief", action="store_true", help=BRIEF_HELP)


def add_batch_parser(sub: argparse._SubParsersAction) -> None:
    """Register the `batch` subcommand."""
    batch = sub.add_parser("batch", help="send a URL list through one session (JSONL out)")
    batch.add_argument("source")
    batch.add_argument("--method", default="GET")
    batch.add_argument("--scope", default=None)
    batch.add_argument("--profile", default="chrome")
    batch.add_argument("--header", action="append", default=[], dest="headers")
    batch.add_argument("--allow-write", action="store_true")
    batch.add_argument("--rate", type=float, default=1.0)
    batch.add_argument("--max", type=int, default=100, dest="budget")
    batch.add_argument("--timeout", type=float, default=20.0)
    batch.add_argument("--out", default=None)
    batch.add_argument("--via-burp", nargs="?", const="127.0.0.1:8080", default=None)
    batch.add_argument("--keep-auth", action="store_true")
    batch.add_argument("--use-cookies", action="store_true")
    batch.add_argument("--jar", default=None)
    batch.add_argument("--brief", action="store_true", help=BRIEF_HELP)


def add_bundle_parser(sub: argparse._SubParsersAction) -> None:
    """Register the `bundle` subcommand."""
    bundle = sub.add_parser(
        "bundle", help="fetch a URL list of assets to files, with a manifest and journal"
    )
    bundle.add_argument("source", help="file with one URL per line, or - for stdin")
    bundle.add_argument("--scope", default=None)
    bundle.add_argument("--profile", default="chrome")
    bundle.add_argument("--header", action="append", default=[], dest="headers")
    bundle.add_argument("--rate", type=float, default=1.0)
    bundle.add_argument("--max", type=int, default=100, dest="budget")
    bundle.add_argument("--timeout", type=float, default=20.0)
    bundle.add_argument(
        "--out", required=True, help="directory for files, manifest.json, and journal.jsonl"
    )
    bundle.add_argument("--via-burp", nargs="?", const="127.0.0.1:8080", default=None)
    bundle.add_argument("--use-cookies", action="store_true")
    bundle.add_argument("--jar", default=None)
    bundle.add_argument("--keep-auth", action="store_true")
    bundle.add_argument("--brief", action="store_true", help=BRIEF_HELP)
    bundle.set_defaults(method="GET", allow_write=False)  # read-only asset fetcher


def build_parser() -> argparse.ArgumentParser:
    """Build the command line interface."""
    epilog = (
        "flags: --scope --profile --header --body --method --allow-write --rate --max\n"
        "       --timeout --out --via-burp --emit --keep-auth --use-cookies --jar --brief\n"
        "commands: get, batch, bundle, cookies\n"
        "bundle writes each body to --out plus manifest.json and appends journal.jsonl"
    )
    parser = argparse.ArgumentParser(prog="requester.py", description=__doc__, epilog=epilog)
    sub = parser.add_subparsers(dest="command", required=True)
    add_get_parser(sub)
    add_batch_parser(sub)
    add_bundle_parser(sub)
    cookies = sub.add_parser("cookies", help="import or inspect a browser-solved cookie set")
    csub = cookies.add_subparsers(dest="cookies_command", required=True)
    cimport = csub.add_parser("import", help="store a cookie set with its User-Agent")
    cimport.add_argument("file")
    cimport.add_argument("--ua", required=True)
    cimport.add_argument("--jar", default=None)
    cshow = csub.add_parser("show", help="print the stored set with values redacted")
    cshow.add_argument("--jar", default=None)
    return parser


def parse_headers(pairs: list[str]) -> dict[str, str]:
    """Turn repeated `K: V` arguments into a dict."""
    headers: dict[str, str] = {}
    for pair in pairs:
        key, sep, value = pair.partition(":")
        if not sep:
            raise SystemExit(f"invalid --header (expected 'Name: value'): {pair}")
        headers[key.strip()] = value.strip()
    return headers


def refusal(url: str, verdict: str, detail: str, code: int) -> int:
    """Emit a minimal record for a request that was never sent."""
    print(json.dumps({"url": url, "verdict": verdict, "verdict_detail": detail}, indent=2))
    print(f"{verdict} {detail}", file=sys.stderr)
    return code


def resolve_request_headers(args: argparse.Namespace, jar: dict[str, Any] | None) -> dict[str, str]:
    """Merge stored cookie-set headers under explicit ones."""
    headers: dict[str, str] = {}
    if args.use_cookies and jar:
        headers.update({str(k): str(v) for k, v in (jar.get("headers") or {}).items()})
    headers.update(parse_headers(args.headers))
    return headers


def check_cookie_binding(
    args: argparse.Namespace, jar: dict[str, Any] | None, headers: dict[str, str]
) -> tuple[str, str] | None:
    """Return (ua, source) or None when the cookie set cannot be used."""
    explicit = header_value(headers, "user-agent")
    if not args.use_cookies:
        return (explicit, "header" if explicit else "library")
    stored = str((jar or {}).get("ua") or "")
    if jar is None:
        return None
    if not explicit or explicit != stored:
        return None
    return explicit, "header"


def execute(
    plan: RequestPlan, budget: Budget, limiter: RateLimiter, session: requests.Session, note: str
) -> tuple[dict[str, Any], int]:
    """Run one plan, write its evidence, and return the record with its exit code."""
    outcome = run_plan(plan, budget, limiter, session)
    record = write_evidence(plan, outcome, note)
    code = outcome.forced_exit or VERDICT_EXITS.get(outcome.verdict, EXIT_NET)
    return record, code


class RefusedError(Exception):
    """A request that must not be sent; carries the verdict and exit code."""

    def __init__(self, verdict: str, detail: str, code: int) -> None:
        """Store the refusal verdict, detail, and exit code."""
        super().__init__(detail)
        self.verdict = verdict
        self.detail = detail
        self.code = code


def aim(args: argparse.Namespace) -> tuple[Any, list[Scope], str]:
    """Validate the target and return (parsed URL, scope, method)."""
    parsed = urlparse(args.url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise RefusedError("error", "URL must be http(s) with a host", EXIT_NET)
    method = args.method.upper()
    if method not in READ_METHODS and not args.allow_write:
        raise RefusedError("error", f"method {method} refused without --allow-write", EXIT_WRITE)
    if args.emit and args.profile == "sweep":
        raise RefusedError("error", "--emit and --profile sweep cannot be combined", EXIT_POLICY)
    scope = load_scope(args.scope) or [Scope(normalize_host(parsed.hostname))]
    if not in_scope(scope, args.url):
        raise RefusedError("offscope", "target is outside scope", EXIT_POLICY)
    return parsed, scope, method


def cookie_context(
    args: argparse.Namespace,
) -> tuple[dict[str, Any] | None, dict[str, str], str, str]:
    """Resolve the cookie jar, request headers, and User-Agent binding."""
    jar = load_jar(args.jar) if args.use_cookies else None
    if args.use_cookies and jar is None:
        raise RefusedError("error", "no cookie jar stored", EXIT_POLICY)
    headers = resolve_request_headers(args, jar)
    binding = check_cookie_binding(args, jar, headers)
    if binding is None:
        raise RefusedError(
            "error", "cookie set requires the exact User-Agent it was solved with", EXIT_POLICY
        )
    ua, ua_source = binding
    return jar, headers, ua, ua_source


def finish_sweep(results: list[dict[str, Any]], brief: bool) -> int:
    """Print sweep results and return the aggregate exit code."""
    if brief:
        for record in results:
            print(json.dumps(brief_record(record)))
    else:
        print(json.dumps({"mode": "sweep", "results": results}, indent=2))
    if any(r["verdict"] == "ok" for r in results):
        return EXIT_OK
    return max(VERDICT_EXITS.get(r["verdict"], EXIT_NET) for r in results)


def cmd_get(args: argparse.Namespace) -> int:
    """Run one `get` invocation."""
    try:
        parsed, scope, method = aim(args)
        jar, headers, ua, ua_source = cookie_context(args)
    except RefusedError as refused:
        return refusal(args.url, refused.verdict, refused.detail, refused.code)

    body = Path(args.body).read_bytes() if args.body else None
    profiles = DEFAULT_PROFILES if args.profile == "sweep" else (args.profile,)
    budget = Budget(args.budget)
    limiter = RateLimiter(args.rate)
    results: list[dict[str, Any]] = []
    last_code = EXIT_OK
    for requested in profiles:
        profile, note = resolve_profile(requested)
        plan = RequestPlan(
            url=args.url,
            method=method,
            headers=headers,
            body=body,
            scope=scope,
            profile=profile,
            via_burp=args.via_burp,
            timeout=args.timeout,
            emit=args.emit,
            keep_auth=args.keep_auth,
            out=args.out,
            ua=ua,
            ua_source=ua_source,
        )
        session = make_session(
            profile, args.via_burp, parsed.scheme, list((jar or {}).get("cookies") or [])
        )
        try:
            record, last_code = execute(plan, budget, limiter, session, note)
        finally:
            session.close()
        if args.emit == "repeater":
            print(json.dumps(repeater_payload(plan), indent=2))
            return last_code
        results.append(record)
        if args.out:
            append_journal(args.out, record.get("url", args.url), record)
        print(
            f"{record['status']} {record['verdict']} {record['url']} ({record['elapsed_ms']}ms)",
            file=sys.stderr,
        )

    if args.profile == "sweep":
        return finish_sweep(results, args.brief)
    record = results[0]
    print(json.dumps(brief_record(record) if args.brief else record, indent=2))
    return last_code


def read_urls(source: str) -> list[str]:
    """Read a URL list from a file, or from stdin when the source is `-`."""
    text = sys.stdin.read() if source == "-" else Path(source).read_text(encoding="utf-8")
    urls = []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped and not stripped.startswith("#"):
            urls.append(stripped)
    return urls


@dataclass
class Batch:
    """Shared state for one batch run."""

    method: str
    scope: list[Scope]
    headers: dict[str, str]
    profile: str
    note: str
    out: str | None
    keep_auth: bool
    via_burp: str | None
    timeout: float
    ua: str
    ua_source: str
    budget: Budget
    limiter: RateLimiter
    sessions: dict[str, requests.Session]


def batch_item(url: str, batch: Batch) -> tuple[dict[str, Any], int]:
    """Send one URL from a batch, or report why it was not sent."""
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        return {"url": url, "verdict": "error", "verdict_detail": "bad URL"}, EXIT_NET
    if not in_scope(batch.scope, url):
        return {"url": url, "verdict": "offscope", "verdict_detail": "outside scope"}, EXIT_POLICY
    plan = RequestPlan(
        url=url,
        method=batch.method,
        headers=batch.headers,
        body=None,
        scope=batch.scope,
        profile=batch.profile,
        via_burp=batch.via_burp,
        timeout=batch.timeout,
        emit=None,
        keep_auth=batch.keep_auth,
        out=batch.out,
        ua=batch.ua,
        ua_source=batch.ua_source,
    )
    session = batch.sessions[parsed.scheme]
    return execute(plan, batch.budget, batch.limiter, session, batch.note)


def emit_unchecked(urls: list[str], codes: list[int]) -> None:
    """Report every URL the budget prevented from being sent."""
    for url in urls[len(codes) :]:
        print(
            json.dumps(
                {
                    "url": url,
                    "verdict": "not_checked",
                    "verdict_detail": "budget exhausted; request never sent",
                }
            )
        )
        codes.append(EXIT_BUDGET)


def emit_batch_record(url: str, record: dict[str, Any], batch: Batch, brief: bool) -> int:
    """Journal and print one batch record; return 1 when a request was sent."""
    if record.get("status") is not None and batch.out:
        append_journal(batch.out, record.get("url", url), record)
    print(json.dumps(brief_record(record) if brief else record))
    return 1 if record.get("status") is not None else 0


def cmd_batch(args: argparse.Namespace) -> int:
    """Send every URL in a list through one session, printing one JSON record per line."""
    urls = read_urls(args.source)
    if not urls:
        return refusal(args.source, "error", "no URLs in the list", EXIT_POLICY)
    try:
        batch = prepare_batch(args, urls)
    except RefusedError as refused:
        return refusal(args.source, refused.verdict, refused.detail, refused.code)
    codes: list[int] = []
    sent = 0
    try:
        for url in urls:
            if batch.budget.remaining <= 0:
                break
            record, code = batch_item(url, batch)
            sent += emit_batch_record(url, record, batch, args.brief)
            codes.append(code)
            if code == EXIT_BUDGET:
                break
        emit_unchecked(urls, codes)
    finally:
        for session in batch.sessions.values():
            session.close()
    print(
        f"{len(urls)} URLs: {sent} sent, {len(urls) - sent} not sent",
        file=sys.stderr,
    )
    return max(codes) if codes else EXIT_OK


def prepare_batch(args: argparse.Namespace, urls: list[str]) -> Batch:
    """Validate batch options and build the shared state."""
    if args.profile == "sweep":
        raise RefusedError("error", "--profile sweep cannot be used with batch", EXIT_POLICY)
    method = args.method.upper()
    if method not in READ_METHODS and not args.allow_write:
        raise RefusedError("error", f"method {method} refused without --allow-write", EXIT_WRITE)
    jar, headers, ua, ua_source = cookie_context(args)
    scope = load_scope(args.scope) or [
        Scope(normalize_host(urlparse(url).hostname or ""))
        for url in urls
        if urlparse(url).hostname
    ]
    profile, note = resolve_profile(args.profile)
    cookies = list((jar or {}).get("cookies") or [])
    return Batch(
        method=method,
        scope=scope,
        headers=headers,
        profile=profile,
        note=note,
        out=args.out,
        keep_auth=args.keep_auth,
        via_burp=args.via_burp,
        timeout=args.timeout,
        ua=ua,
        ua_source=ua_source,
        budget=Budget(args.budget),
        limiter=RateLimiter(args.rate),
        sessions={
            scheme: make_session(profile, args.via_burp, scheme, cookies)
            for scheme in ("http", "https")
        },
    )


def _bundle_name(url: str) -> str:
    """Derive a safe relative file path for a fetched URL under the out dir."""
    parsed = urlparse(url)
    host = normalize_host(parsed.hostname or "unknown")
    if parsed.port:
        host = f"{host}-{parsed.port}"
    segments = [
        "_parent" if seg == ".." else seg
        for seg in (parsed.path or "/").split("/")
        if seg not in ("", ".")
    ]
    return "/".join([host, *segments])


def load_manifest(out: Path) -> dict[str, dict[str, Any]]:
    """Read the existing manifest's file table, if any."""
    path = out / "manifest.json"
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        files = data.get("files")
        return dict(files) if isinstance(files, dict) else {}
    except (json.JSONDecodeError, OSError):
        return {}


def write_manifest(out: Path, files: dict[str, dict[str, Any]]) -> None:
    """Rewrite the manifest as the union of everything ever fetched into out."""
    out.mkdir(parents=True, exist_ok=True)
    table = {
        "generated": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "out": str(out),
        "count": len(files),
        "files": dict(sorted(files.items())),
    }
    (out / "manifest.json").write_text(json.dumps(table, indent=2) + "\n", encoding="utf-8")


def store_asset(out: Path, url: str, body_file: Path) -> tuple[str, str, int]:
    """Copy a fetched body to its stable path; return (relpath, sha256, bytes)."""
    rel = _bundle_name(url)
    dest = out / rel
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(body_file, dest)
    return rel, sha256_of_file(dest), dest.stat().st_size


def bundle_item(
    url: str, batch: Batch, out: Path, files: dict[str, dict[str, Any]], brief: bool
) -> int:
    """Fetch one URL into the bundle directory and update the manifest."""
    record, code = batch_item(url, batch)
    if record.get("status") is not None:
        if record.get("body_file"):
            rel, digest, size = store_asset(out, record["url"], Path(record["body_file"]))
            files[record["url"]] = {
                "path": rel,
                "sha256": digest,
                "bytes": size,
                "status": record["status"],
                "verdict": record["verdict"],
                "record_file": record.get("record_file"),
            }
            write_manifest(out, files)
        append_journal(str(out), record.get("url", url), record)
    print(json.dumps(brief_record(record) if brief else record))
    return code


def cmd_bundle(args: argparse.Namespace) -> int:
    """Fetch a URL list of assets to files, with a manifest and append-only journal."""
    urls = read_urls(args.source)
    if not urls:
        return refusal(args.source, "error", "no URLs in the list", EXIT_POLICY)
    if args.profile == "sweep":
        detail = "--profile sweep cannot be used with bundle"
        return refusal(args.source, "error", detail, EXIT_POLICY)
    try:
        batch = prepare_batch(args, urls)
    except RefusedError as refused:
        return refusal(args.source, refused.verdict, refused.detail, refused.code)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    files = load_manifest(out)
    codes: list[int] = []
    fetched = 0
    try:
        for url in urls:
            if batch.budget.remaining <= 0:
                break
            code = bundle_item(url, batch, out, files, args.brief)
            codes.append(code)
            if code == EXIT_BUDGET:
                break
            fetched += 1
        emit_unchecked(urls, codes)
    finally:
        for session in batch.sessions.values():
            session.close()
    print(
        f"{len(urls)} URLs: {fetched} fetched, {len(urls) - fetched} not sent; "
        f"manifest {out / 'manifest.json'}; journal {out / 'journal.jsonl'}",
        file=sys.stderr,
    )
    return max(codes) if codes else EXIT_OK


def cmd_cookies(args: argparse.Namespace) -> int:
    """Run one `cookies` invocation."""
    path = jar_path(args.jar)
    if args.cookies_command == "import":
        raw = json.loads(Path(args.file).read_text(encoding="utf-8"))
        if isinstance(raw, dict):
            cookies = raw.get("cookies") or []
            stored_headers = raw.get("headers") or {}
        else:
            cookies, stored_headers = raw, {}
        if not cookies:
            return refusal(args.file, "error", "no cookies in file", EXIT_POLICY)
        stored_headers.setdefault("User-Agent", args.ua)
        payload = {"ua": args.ua, "headers": stored_headers, "cookies": cookies}
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        path.chmod(0o600)
        print(json.dumps({"stored": str(path), "cookies": len(cookies), "ua": args.ua}, indent=2))
        return EXIT_OK

    jar = load_jar(args.jar)
    if jar is None:
        return refusal(str(path), "error", "no cookie jar stored", EXIT_POLICY)
    shown = [{**c, "value": "[REDACTED]"} for c in jar.get("cookies", [])]
    print(json.dumps({"path": str(path), "ua": jar.get("ua"), "cookies": shown}, indent=2))
    return EXIT_OK


def main(argv: list[str] | None = None) -> int:
    """Entry point: dispatch the subcommand and return an exit code."""
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "cookies":
        return cmd_cookies(args)
    if args.command == "batch":
        return cmd_batch(args)
    if args.command == "bundle":
        return cmd_bundle(args)
    return cmd_get(args)


if __name__ == "__main__":
    raise SystemExit(main())
