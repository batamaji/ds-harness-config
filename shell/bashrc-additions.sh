# shellcheck shell=bash
# Shell additions for this setup — review, then append to ~/.bashrc yourself.
#
# The agent guard denies editing shell rc files, deliberately: a planted line in
# ~/.bashrc survives every future session. Apply this by hand:
#
#   cat ~/ds-harness-config/shell/bashrc-additions.sh >> ~/.bashrc
#   chmod 600 ~/.bashrc
#   source ~/.bashrc
#
# --- Secrets -----------------------------------------------------------------
# ~/.bashrc currently holds live SHODAN_KEY, NVD_API_KEY and VT_API_KEY in a
# world-readable file (mode 644). Rotate all three, then move them out:
#
#   install -d -m 700 ~/.config/secrets
#   install -m 600 /dev/null ~/.config/secrets/api.env
#   $EDITOR ~/.config/secrets/api.env        # one KEY=value per line
#
# and delete the export lines from ~/.bashrc. This block loads them if present.

if [ -r "$HOME/.config/secrets/api.env" ]; then
  set -a
  # shellcheck disable=SC1091
  . "$HOME/.config/secrets/api.env"
  set +a
fi

# --- History -----------------------------------------------------------------
# 1000 entries is a few days of work. Command history is audit material for
# security engagements; keep it and timestamp it.
export HISTSIZE=50000
export HISTFILESIZE=100000
export HISTTIMEFORMAT='%F %T '
shopt -s histappend
HISTCONTROL=ignoreboth:erasedups

# --- Burp Suite (Burp runs on Windows; WSL is in mirrored networking mode) ----
# 8080 is the proxy listener, 9876 is the MCP Server extension (SSE).
BURP_HOST=${BURP_HOST:-127.0.0.1}
BURP_PROXY_PORT=${BURP_PROXY_PORT:-8080}
BURP_MCP_PORT=${BURP_MCP_PORT:-9876}

burp-on() {
  export http_proxy="http://${BURP_HOST}:${BURP_PROXY_PORT}"
  export https_proxy="$http_proxy"
  export HTTP_PROXY="$http_proxy"
  export HTTPS_PROXY="$http_proxy"
  # Keep local services and the MCP bridge off the proxy, and dsh's DeepSeek API
  # calls too: Node does not trust Burp's CA by default, and the requests carry
  # the API key and account token.
  export no_proxy="localhost,127.0.0.1,::1,.deepseek.com"
  export NO_PROXY="$no_proxy"
  echo "proxy on -> ${http_proxy} (no_proxy=${no_proxy})"
}

burp-off() {
  unset http_proxy https_proxy HTTP_PROXY HTTPS_PROXY no_proxy NO_PROXY
  echo "proxy off -> direct"
}

burp-check() {
  local p
  for p in "${BURP_PROXY_PORT}" "${BURP_MCP_PORT}"; do
    if timeout 2 bash -c "echo > /dev/tcp/${BURP_HOST}/${p}" 2>/dev/null; then
      echo "reachable   ${BURP_HOST}:${p}"
    else
      echo "unreachable ${BURP_HOST}:${p}"
    fi
  done
}

# Burp Pro CLI parsing: point these at the Windows install from WSL.
# export BURP_JAVA="/mnt/c/Program Files/BurpSuitePro/jre/bin/java.exe"
# export BURP_JAR="/mnt/c/Program Files/BurpSuitePro/burpsuite_pro.jar"

# --- TLS trust under a proxy -------------------------------------------------
# Burp's CA is in the system store, but uv and Node ship their own root bundles
# and do not read it. With the proxy on, `uvx` fails PyPI with UnknownIssuer and
# dsh's DeepSeek calls fail TLS. Both switches make the child use the system
# store. Verified 2026-11-26 with Burp running: uv opens the PortSwigger CA only
# with UV_SYSTEM_CERTS=1, and Node lists it only with NODE_USE_SYSTEM_CA=1.
export UV_SYSTEM_CERTS="${UV_SYSTEM_CERTS:-1}"
export NODE_USE_SYSTEM_CA="${NODE_USE_SYSTEM_CA:-1}"

# --- Python ------------------------------------------------------------------
# Activating the CTF venv in every interactive shell puts its Python first
# everywhere. Guard it so a broken venv cannot break login, and keep the option
# to skip it:  NO_CTF_VENV=1 bash
if [ -z "${NO_CTF_VENV:-}" ] && [ -f "$HOME/.ctf-tools/venv/bin/activate" ]; then
  # shellcheck disable=SC1091
  . "$HOME/.ctf-tools/venv/bin/activate"
fi

# --- Harness startup ---------------------------------------------------------
# Cache V8 compile output keyed by source file, so the ~200 plugin entries dsh
# composes are not recompiled from scratch on every start. Measured 2026-11-14
# on this machine, three interleaved runs each way: 5.5s to the printed web URL
# without it, 4.6s with it. The first start after a package upgrade repopulates
# the cache (~30 MB under ~/.cache) and gains nothing; every later start does.
export NODE_COMPILE_CACHE="${XDG_CACHE_HOME:-$HOME/.cache}/dsh/node-compile-cache"

# --- PATH hygiene ------------------------------------------------------------
# The current file prepends ~/.local/bin three times and ~/.strix/bin twice.
# Deduplicate once, at the end, preserving the first occurrence of each entry.
dedupe_path() {
  local out="" dir
  local IFS=:
  for dir in $PATH; do
    [ -n "$dir" ] || continue
    case ":${out}:" in
    *":${dir}:"*) continue ;;
    esac
    out=${out:+${out}:}${dir}
  done
  PATH=$out
  export PATH
}
dedupe_path
