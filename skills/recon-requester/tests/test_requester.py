"""Tests for the recon requester.

Everything runs against loopback fixtures: no DNS, no external network.
"""

from __future__ import annotations

import importlib.util
import io
import json
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "requester.py"
CAP = 5 * 1024 * 1024


def _load() -> Any:
    spec = importlib.util.spec_from_file_location("requester", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    sys.modules["requester"] = module
    spec.loader.exec_module(module)
    return module


requester = _load()
BIG = b"x" * (6 * 1024 * 1024)

STATIC_ROUTES: dict[str, tuple[int, dict[str, str], bytes]] = {
    "/cf": (403, {"cf-mitigated": "challenge"}, b"<title>Just a moment...</title>"),
    "/cf-ray": (200, {"cf-ray": "8abc"}, b"normal page"),
    "/akamai": (403, {}, b"<h1>Reference #18.abcd1234</h1>"),
    "/datadome": (403, {"x-datadome": "protected"}, b"blocked"),
    "/imperva": (403, {}, b"Incapsula incident ID: 123-456"),
    "/429": (429, {}, b"slow down"),
    "/403": (403, {}, b"Access denied"),
    "/redir-chain": (302, {"Location": "/redir-chain-2"}, b""),
    "/redir-chain-2": (302, {"Location": "/ok"}, b""),
    "/big": (200, {}, BIG),
    "/write": (200, {}, b"written"),
}


class Handler(BaseHTTPRequestHandler):
    """Serve the fixture routes the tests assert on."""

    protocol_version = "HTTP/1.1"

    def do_GET(self) -> None:
        self._route()

    def do_HEAD(self) -> None:
        self._route()

    def do_OPTIONS(self) -> None:
        self._route()

    def do_POST(self) -> None:
        self._route()

    def _route(self) -> None:
        state = self.server.state  # type: ignore[attr-defined]
        state["requests"].append(
            {
                "method": self.command,
                "path": self.path,
                "host": self.headers.get("Host", ""),
                "headers": dict(self.headers),
                "at": time.monotonic(),
            }
        )
        status, headers, body = self._response(state)
        self.send_response(status)
        for key, value in headers.items():
            self.send_header(key, value)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _response(self, state: dict[str, Any]) -> tuple[int, dict[str, str], bytes]:
        path = self.path.split("?")[0]
        if path == "/redir-off":
            return 302, {"Location": state["redirect_to"]}, b""
        if path == "/host":
            return 200, {}, self.headers.get("Host", "").encode()
        return STATIC_ROUTES.get(path, (200, {}, b"hello world"))

    def log_message(self, *args: Any) -> None:
        """Silence request logging."""


class ProxyHandler(BaseHTTPRequestHandler):
    """Record proxied requests; the requester must reach this when --via-burp is set."""

    protocol_version = "HTTP/1.1"

    def do_GET(self) -> None:
        self.server.state["requests"].append(  # type: ignore[attr-defined]
            {"path": self.path, "at": time.monotonic()}
        )
        body = b"proxied"
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args: Any) -> None:
        """Silence request logging."""


def _serve(handler: type[BaseHTTPRequestHandler], state: dict[str, Any]) -> ThreadingHTTPServer:
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    server.state = state  # type: ignore[attr-defined]
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


@pytest.fixture(scope="session")
def servers() -> Any:
    """Two target servers and one recording proxy, all on loopback."""
    second = _serve(Handler, {"requests": []})
    state = {"requests": [], "redirect_to": f"http://127.0.0.1:{second.server_port}/ok"}
    first = _serve(Handler, state)
    proxy = _serve(ProxyHandler, {"requests": []})
    yield {
        "base": f"http://127.0.0.1:{first.server_port}",
        "port": first.server_port,
        "state": state,
        "other": second,
        "other_base": f"http://127.0.0.1:{second.server_port}",
        "other_state": second.state,  # type: ignore[attr-defined]
        "proxy": proxy,
        "proxy_port": proxy.server_port,
        "proxy_state": proxy.state,  # type: ignore[attr-defined]
    }
    for server in (first, second, proxy):
        server.shutdown()


@pytest.fixture
def out(tmp_path: Path) -> Path:
    """Per-test evidence directory."""
    return tmp_path


def call(capsys: pytest.CaptureFixture[str], argv: list[str]) -> tuple[int, Any]:
    """Run the CLI in-process and parse its stdout JSON."""
    code = requester.main(argv)
    return code, json.loads(capsys.readouterr().out)


def get(servers: Any, out: Path, path: str, *extra: str) -> list[str]:
    """Build a `get` argv with a quiet rate and isolated evidence directory."""
    return ["get", servers["base"] + path, "--out", str(out), "--rate", "0", *extra]


def test_ok(servers: Any, out: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code, record = call(capsys, get(servers, out, "/ok"))
    assert code == requester.EXIT_OK
    assert record["verdict"] == "ok"
    assert record["status"] == 200
    assert record["body_file"]
    assert Path(record["body_file"]).read_bytes() == b"hello world"


def test_cloudflare_challenge_is_blocked(servers: Any, out: Path, capsys) -> None:
    code, record = call(capsys, get(servers, out, "/cf"))
    assert code == requester.EXIT_BLOCKED
    assert record["verdict"] == "blocked_cloudflare"
    assert "cf-mitigated" in record["marker"]


def test_cf_ray_alone_is_not_a_block(servers: Any, out: Path, capsys) -> None:
    code, record = call(capsys, get(servers, out, "/cf-ray"))
    assert code == requester.EXIT_OK
    assert record["verdict"] == "ok"


@pytest.mark.parametrize(
    ("path", "verdict"),
    [
        ("/akamai", "blocked_akamai"),
        ("/datadome", "blocked_datadome"),
        ("/imperva", "blocked_imperva"),
        ("/403", "blocked_generic"),
        ("/429", "rate_limited"),
    ],
)
def test_known_blocks(servers: Any, out: Path, capsys, path: str, verdict: str) -> None:
    code, record = call(capsys, get(servers, out, path))
    assert record["verdict"] == verdict
    assert code == requester.VERDICT_EXITS[verdict]


def test_out_of_scope_is_refused_before_sending(servers: Any, out: Path, capsys, tmp_path) -> None:
    scope = tmp_path / "scope.txt"
    scope.write_text("example.com\n", encoding="utf-8")
    before = len(servers["state"]["requests"])
    code, record = call(capsys, get(servers, out, "/ok", "--scope", str(scope)))
    assert code == requester.EXIT_POLICY
    assert record["verdict"] == "offscope"
    assert len(servers["state"]["requests"]) == before


def test_redirect_leaving_scope_stops(servers: Any, out: Path, capsys, tmp_path) -> None:
    scope = tmp_path / "scope.txt"
    scope.write_text(f"127.0.0.1:{servers['port']}\n", encoding="utf-8")
    before = len(servers["other_state"]["requests"])
    code, record = call(capsys, get(servers, out, "/redir-off", "--scope", str(scope)))
    assert code == requester.EXIT_POLICY
    assert record["verdict"] == "offscope"
    assert len(record["redirect_chain"]) == 1
    assert len(servers["other_state"]["requests"]) == before


def test_write_method_needs_allow_write(servers: Any, out: Path, capsys) -> None:
    before = len(servers["state"]["requests"])
    code, _record = call(capsys, get(servers, out, "/write", "--method", "POST"))
    assert code == requester.EXIT_WRITE
    assert len(servers["state"]["requests"]) == before


def test_write_method_allowed(servers: Any, out: Path, capsys) -> None:
    code, record = call(capsys, get(servers, out, "/write", "--method", "POST", "--allow-write"))
    assert code == requester.EXIT_OK
    assert record["status"] == 200
    assert servers["state"]["requests"][-1]["method"] == "POST"


def test_budget_exhaustion(servers: Any, out: Path, capsys) -> None:
    code, record = call(capsys, get(servers, out, "/redir-chain", "--max", "1"))
    assert code == requester.EXIT_BUDGET
    assert record["verdict_detail"] == "request budget exhausted"


def test_authorization_header_is_redacted(servers: Any, out: Path, capsys) -> None:
    code, record = call(
        capsys, get(servers, out, "/ok", "--header", "Authorization: Bearer sekrit")
    )
    assert code == requester.EXIT_OK
    assert record["request_headers"]["Authorization"] == "[REDACTED]"
    assert "sekrit" not in json.dumps(record)


def test_keep_auth_disables_redaction(servers: Any, out: Path, capsys) -> None:
    code, record = call(
        capsys, get(servers, out, "/ok", "--header", "Authorization: Bearer sekrit", "--keep-auth")
    )
    assert code == requester.EXIT_OK
    assert record["request_headers"]["Authorization"] == "Bearer sekrit"


def test_cookie_jar_replays_with_its_ua(servers: Any, out: Path, capsys, tmp_path) -> None:
    source = tmp_path / "cookies.json"
    source.write_text(
        json.dumps([{"name": "session", "value": "abc", "domain": "127.0.0.1"}]), "utf-8"
    )
    jar = tmp_path / "jar.json"
    code, imported = call(
        capsys, ["cookies", "import", str(source), "--ua", "UA-X", "--jar", str(jar)]
    )
    assert code == requester.EXIT_OK
    assert imported["cookies"] == 1
    code, record = call(capsys, get(servers, out, "/ok", "--use-cookies", "--jar", str(jar)))
    assert code == requester.EXIT_OK
    assert record["ua"] == "UA-X"
    sent = {k.lower(): v for k, v in servers["state"]["requests"][-1]["headers"].items()}
    assert "session=abc" in sent.get("cookie", "")


def test_cookie_jar_rejects_a_different_ua(servers: Any, out: Path, capsys, tmp_path) -> None:
    source = tmp_path / "cookies.json"
    source.write_text(json.dumps([{"name": "session", "value": "abc"}]), "utf-8")
    jar = tmp_path / "jar.json"
    call(capsys, ["cookies", "import", str(source), "--ua", "UA-X", "--jar", str(jar)])
    code, record = call(
        capsys,
        get(
            servers, out, "/ok", "--use-cookies", "--jar", str(jar), "--header", "User-Agent: UA-Y"
        ),
    )
    assert code == requester.EXIT_POLICY
    assert "User-Agent" in record["verdict_detail"]


def test_via_burp_reaches_the_proxy(servers: Any, out: Path, capsys) -> None:
    before = len(servers["proxy_state"]["requests"])
    code, _record = call(
        capsys,
        get(servers, out, "/ok", "--via-burp", f"127.0.0.1:{servers['proxy_port']}"),
    )
    assert code == requester.EXIT_OK
    assert len(servers["proxy_state"]["requests"]) > before
    assert f"127.0.0.1:{servers['port']}" in servers["proxy_state"]["requests"][-1]["path"]


def test_emit_repeater_shape(servers: Any, out: Path, capsys) -> None:
    code, payload = call(capsys, get(servers, out, "/ok", "--emit", "repeater"))
    assert code == requester.EXIT_OK
    assert set(payload) == {
        "pseudoHeaders",
        "headers",
        "targetHostname",
        "targetPort",
        "usesHttps",
        "requestBody",
    }
    assert payload["pseudoHeaders"][":method"] == "GET"
    assert payload["usesHttps"] is False


def test_default_scope_allows_same_host_redirect(servers: Any, out: Path, capsys) -> None:
    code, record = call(capsys, get(servers, out, "/redir-off"))
    assert code == requester.EXIT_OK
    assert record["url"] == servers["other_base"] + "/ok"
    assert [hop["status"] for hop in record["redirect_chain"]] == [302, 200]


def test_emit_and_sweep_are_refused(servers: Any, out: Path, capsys) -> None:
    code, record = call(
        capsys, get(servers, out, "/ok", "--emit", "repeater", "--profile", "sweep")
    )
    assert code == requester.EXIT_POLICY
    assert "cannot be combined" in record["verdict_detail"]


def test_http_targets_do_not_h2c_upgrade(servers: Any, out: Path, capsys) -> None:
    code, _ = call(capsys, get(servers, out, "/ok"))
    assert code == requester.EXIT_OK
    sent = {k.lower() for k in servers["state"]["requests"][-1]["headers"]}
    assert "http2-settings" not in sent
    assert "upgrade" not in sent


def test_host_header_override_reaches_server(servers: Any, out: Path, capsys) -> None:
    code, _ = call(capsys, get(servers, out, "/host", "--header", "Host: ctf.local"))
    assert code == requester.EXIT_OK
    assert servers["state"]["requests"][-1]["host"] == "ctf.local"


def test_rate_limit_spaces_requests(servers: Any, out: Path, capsys) -> None:
    before = len(servers["state"]["requests"])
    code, _ = call(
        capsys, ["get", servers["base"] + "/redir-chain", "--out", str(out), "--rate", "10"]
    )
    assert code == requester.EXIT_OK
    stamps = [r["at"] for r in servers["state"]["requests"][before:]]
    assert len(stamps) == 3
    assert stamps[-1] - stamps[0] >= 0.15


def test_body_is_capped(servers: Any, out: Path, capsys) -> None:
    code, record = call(capsys, get(servers, out, "/big"))
    assert code == requester.EXIT_OK
    assert record["body_truncated"] is True
    assert Path(record["body_file"]).stat().st_size <= CAP


def test_profile_sweep_reports_each_profile(servers: Any, out: Path, capsys) -> None:
    code, payload = call(capsys, get(servers, out, "/ok", "--profile", "sweep"))
    assert code == requester.EXIT_OK
    assert payload["mode"] == "sweep"
    assert len(payload["results"]) == 3
    assert all(r["verdict"] == "ok" for r in payload["results"])


def test_help_lists_named_flags(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exit_info:
        requester.main(["--help"])
    assert exit_info.value.code == 0
    text = capsys.readouterr().out
    for flag in ("--scope", "--profile", "--via-burp", "--emit", "--allow-write", "--rate"):
        assert flag in text


def test_head_request_has_no_body(servers: Any, out: Path, capsys) -> None:
    code, record = call(capsys, get(servers, out, "/ok", "--method", "HEAD"))
    assert code == requester.EXIT_OK
    assert record["status"] == 200
    assert Path(record["body_file"]).read_bytes() == b""


def test_batch_runs_each_url(servers: Any, out: Path, capsys, tmp_path) -> None:
    urls = tmp_path / "urls.txt"
    urls.write_text(f"{servers['base']}/ok\n{servers['base']}/cf\n", encoding="utf-8")
    code = requester.main(["batch", str(urls), "--out", str(out), "--rate", "0"])
    lines = [json.loads(line) for line in capsys.readouterr().out.splitlines() if line.strip()]
    assert code == requester.EXIT_BLOCKED
    assert [r["verdict"] for r in lines] == ["ok", "blocked_cloudflare"]


def test_batch_refuses_offscope(servers: Any, out: Path, capsys, tmp_path) -> None:
    urls = tmp_path / "urls.txt"
    urls.write_text(f"{servers['base']}/ok\n", encoding="utf-8")
    scope = tmp_path / "scope.txt"
    scope.write_text("example.com\n", encoding="utf-8")
    before = len(servers["state"]["requests"])
    code = requester.main(
        ["batch", str(urls), "--scope", str(scope), "--out", str(out), "--rate", "0"]
    )
    lines = [json.loads(line) for line in capsys.readouterr().out.splitlines() if line.strip()]
    assert code == requester.EXIT_POLICY
    assert lines[0]["verdict"] == "offscope"
    assert len(servers["state"]["requests"]) == before


def test_batch_shares_the_rate_limit(servers: Any, out: Path, capsys, tmp_path) -> None:
    urls = tmp_path / "urls.txt"
    urls.write_text(f"{servers['base']}/ok\n{servers['base']}/ok\n", encoding="utf-8")
    before = len(servers["state"]["requests"])
    code = requester.main(["batch", str(urls), "--out", str(out), "--rate", "10"])
    assert code == requester.EXIT_OK
    stamps = [r["at"] for r in servers["state"]["requests"][before:]]
    assert len(stamps) == 2
    assert stamps[1] - stamps[0] >= 0.08


def test_batch_reads_stdin(servers: Any, out: Path, capsys, monkeypatch) -> None:
    monkeypatch.setattr("sys.stdin", io.StringIO(f"{servers['base']}/ok\n"))
    code = requester.main(["batch", "-", "--out", str(out), "--rate", "0"])
    lines = [json.loads(line) for line in capsys.readouterr().out.splitlines() if line.strip()]
    assert code == requester.EXIT_OK
    assert lines[0]["verdict"] == "ok"


def test_batch_rejects_sweep(servers: Any, out: Path, capsys, tmp_path) -> None:
    urls = tmp_path / "urls.txt"
    urls.write_text(f"{servers['base']}/ok\n", encoding="utf-8")
    code = requester.main(["batch", str(urls), "--profile", "sweep", "--out", str(out)])
    record = json.loads(capsys.readouterr().out)
    assert code == requester.EXIT_POLICY
    assert "cannot be used with batch" in record["verdict_detail"]


def test_cookie_jar_is_private(capsys, tmp_path) -> None:
    source = tmp_path / "cookies.json"
    source.write_text(json.dumps([{"name": "session", "value": "abc"}]), encoding="utf-8")
    jar = tmp_path / "jar.json"
    code = requester.main(["cookies", "import", str(source), "--ua", "UA-X", "--jar", str(jar)])
    assert code == requester.EXIT_OK
    assert jar.stat().st_mode & 0o777 == 0o600


def test_cookies_show_redacts_values(capsys, tmp_path) -> None:
    source = tmp_path / "cookies.json"
    source.write_text(json.dumps([{"name": "session", "value": "secret"}]), encoding="utf-8")
    jar = tmp_path / "jar.json"
    requester.main(["cookies", "import", str(source), "--ua", "UA-X", "--jar", str(jar)])
    capsys.readouterr()
    code, shown = call(capsys, ["cookies", "show", "--jar", str(jar)])
    assert code == requester.EXIT_OK
    assert shown["cookies"][0]["value"] == "[REDACTED]"


def test_batch_reports_unchecked_urls(servers: Any, out: Path, capsys, tmp_path) -> None:
    urls = tmp_path / "urls.txt"
    urls.write_text(
        f"{servers['base']}/ok\n{servers['base']}/ok\n{servers['base']}/ok\n", encoding="utf-8"
    )
    code = requester.main(["batch", str(urls), "--out", str(out), "--rate", "0", "--max", "1"])
    captured = capsys.readouterr()
    lines = [json.loads(line) for line in captured.out.splitlines() if line.strip()]
    assert code == requester.EXIT_BUDGET
    assert [r["verdict"] for r in lines] == ["ok", "not_checked", "not_checked"]
    assert "1 sent, 2 not sent" in captured.err
