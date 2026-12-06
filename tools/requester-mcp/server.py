"""Typed MCP front door for the recon-requester CLI.

The CLI is the one implementation of the contract (scope, rate, budget, verdict
classification, redacted evidence). This server only maps typed tool calls onto
CLI invocations and hands the CLI's JSON back, so a model never re-learns the
interface from prose and can never build a request the CLI would refuse.

Run: uv run --no-project /home/sharaf/ds-harness-config/tools/requester-mcp/server.py
"""

# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "mcp==2.3.0",
#   "curl_cffi==0.17.0",
# ]
# ///

from __future__ import annotations

import io
import sys
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import NamedTemporaryFile

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "skills" / "recon-requester" / "scripts"))

import requester  # noqa: E402
from mcp.server import MCPServer  # noqa: E402

mcp = MCPServer(
    "recon-requester",
    instructions=(
        "Browser-impersonating HTTP requests for authorized bug-hunting targets. "
        "Every call enforces scope (default: the target host), rate, and budget; "
        "responses are classified ok/blocked_*/rate_limited/error with redacted "
        "evidence under an evidence directory. Refusals are returned as records, "
        "never sent. Opening a real browser when a block is reported is the "
        "caller's decision."
    ),
)


def _run(argv: list[str]) -> str:
    """Invoke the CLI and return its stdout and stderr as the tool result.

    stdout/stderr are redirected for the duration of the call: the MCP stdio
    transport owns fd 1, and any CLI print that leaked into it would corrupt
    the protocol stream.
    """
    stdout = io.StringIO()
    stderr = io.StringIO()
    with redirect_stdout(stdout), redirect_stderr(stderr):
        code = requester.main(argv)
    text = stdout.getvalue()
    tail = stderr.getvalue().strip()
    return f"exit {code}\n{text}" + (f"\n[stderr] {tail}" if tail else "")


def _with_scope(scope: list[str] | None, argv: list[str]) -> tuple[list[str], list[str]]:
    """Append --scope to argv, materializing entries into a temp scope file.

    The CLI's --scope flag takes a file of host entries (host, host:port,
    *.wildcard), not an inline string, so the typed tool surfaces the entries
    and writes them out for the call. Returns (argv, temp paths to clean up).
    """
    if not scope:
        return argv, []
    with NamedTemporaryFile("w", suffix=".scope", delete=False) as handle:
        for entry in scope:
            handle.write(entry + "\n")
        path = handle.name
    return [*argv, "--scope", path], [path]


def _flags(  # noqa: PLR0913 -- carries the typed MCP request contract; flat kwargs mirror the tool schema
    argv: list[str],
    *,
    profile: str,
    rate: float,
    max_requests: int,
    timeout: float,
    via_burp: str | None,
    use_cookies: bool,
    jar: str | None,
    keep_auth: bool,
    out: str | None,
    brief: bool,
) -> list[str]:
    """Append the shared request flags."""
    if profile:
        argv += ["--profile", profile]
    if via_burp:
        argv += ["--via-burp", via_burp]
    if use_cookies:
        argv.append("--use-cookies")
    if jar:
        argv += ["--jar", jar]
    if keep_auth:
        argv.append("--keep-auth")
    argv += ["--rate", str(rate), "--max", str(max_requests), "--timeout", str(timeout)]
    if out:
        argv += ["--out", out]
    if brief:
        argv.append("--brief")
    return argv


def _call(argv: list[str], temps: list[str]) -> str:
    """Run the CLI and clean up any temp files the invocation materialized."""
    try:
        return _run(argv)
    finally:
        for path in temps:
            Path(path).unlink(missing_ok=True)


@mcp.tool()
def request(  # noqa: PLR0913,PLR0917 -- flat typed params ARE the MCP tool schema
    url: str,
    scope: list[str] | None = None,
    method: str = "GET",
    headers: list[str] | None = None,
    profile: str = "chrome",
    via_burp: str | None = None,
    use_cookies: bool = False,
    jar: str | None = None,
    keep_auth: bool = False,
    rate: float = 1.0,
    max_requests: int = 100,
    timeout: float = 20.0,
    out: str | None = None,
    brief: bool = True,
) -> str:
    """Send one HTTP request to an in-scope target and return its verdict record.

    `scope` is a list of scope entries (host, host:port, *.wildcard); when
    omitted the target's own host is the scope. `headers` is a list of
    "Name: value" strings. `use_cookies` replays a previously imported browser
    cookie set (see import_cookies) and requires the exact User-Agent it was
    solved with. Default output is the brief record: url, status, verdict,
    record_file, body_file; pass brief=False for the full record. Write methods
    are refused; opening a real browser is the caller's decision when the
    verdict is a block.
    """
    argv: list[str] = ["get", url, "--method", method]
    for header in headers or []:
        argv += ["--header", header]
    argv, temps = _with_scope(scope, argv)
    _flags(
        argv,
        profile=profile,
        rate=rate,
        max_requests=max_requests,
        timeout=timeout,
        via_burp=via_burp,
        use_cookies=use_cookies,
        jar=jar,
        keep_auth=keep_auth,
        out=out,
        brief=brief,
    )
    return _call(argv, temps)


@mcp.tool()
def batch(  # noqa: PLR0913,PLR0917 -- flat typed params ARE the MCP tool schema
    urls: list[str],
    scope: list[str] | None = None,
    headers: list[str] | None = None,
    profile: str = "chrome",
    via_burp: str | None = None,
    use_cookies: bool = False,
    jar: str | None = None,
    keep_auth: bool = False,
    rate: float = 1.0,
    max_requests: int = 100,
    timeout: float = 20.0,
    out: str | None = None,
    brief: bool = True,
) -> str:
    """Send a list of URLs through one session, one JSON record per line.

    Same scope/rate/budget/cookie semantics as request. GET-only: write methods
    are refused by the CLI.
    """
    with NamedTemporaryFile("w", suffix=".urls", delete=False) as handle:
        for url in urls:
            handle.write(url + "\n")
        urls_path = handle.name
    argv: list[str] = ["batch", urls_path]
    for header in headers or []:
        argv += ["--header", header]
    argv, temps = _with_scope(scope, argv)
    _flags(
        argv,
        profile=profile,
        rate=rate,
        max_requests=max_requests,
        timeout=timeout,
        via_burp=via_burp,
        use_cookies=use_cookies,
        jar=jar,
        keep_auth=keep_auth,
        out=out,
        brief=brief,
    )
    temps.append(urls_path)
    return _call(argv, temps)


@mcp.tool()
def import_cookies(file: str, ua: str, jar: str | None = None) -> str:
    """Store a browser-solved cookie set with its exact User-Agent.

    Accepts an agent-browser/Playwright state file ({"cookies": [...], ...}) or a
    bare list of cookie objects. Stored with 0600 permissions under the state
    directory (or `jar`).
    """
    argv = ["cookies", "import", file, "--ua", ua]
    if jar:
        argv += ["--jar", jar]
    return _call(argv, [])


@mcp.tool()
def cookies(jar: str | None = None) -> str:
    """Show the stored cookie set with all values redacted."""
    argv = ["cookies", "show"]
    if jar:
        argv += ["--jar", jar]
    return _call(argv, [])


if __name__ == "__main__":
    mcp.run(transport="stdio")
