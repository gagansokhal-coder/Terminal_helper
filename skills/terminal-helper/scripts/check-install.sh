#!/usr/bin/env bash
# Read-only installation and daemon check for Terminal_helper (ggnmem).
# Never installs software, downloads binaries, modifies files, or sends data.
#
# Exit codes:
#   0 - ggnmem is installed and daemon is running
#   1 - ggnmem is not installed or OS is unsupported
#   2 - ggnmem is installed, but daemon is not running

set -u

OS="$(uname -s 2>/dev/null || echo unknown)"
ARCH="$(uname -m 2>/dev/null || echo unknown)"
IS_WSL="no"
if [ -r /proc/version ] && grep -qi microsoft /proc/version 2>/dev/null; then
    IS_WSL="yes"
fi

echo "=== Terminal_helper (ggnmem) Environment Check ==="
echo "OS:           $OS (arch: $ARCH, wsl: $IS_WSL)"

if [ "$OS" != "Linux" ]; then
    echo "Status:       [UNSUPPORTED] Official ggnmem releases support Linux, WSL, and Windows x86_64."
    echo "              macOS and '$OS' are not officially supported by release binaries or install.sh."
    exit 1
fi

DEFAULT_BIN_DIR="$HOME/.local/bin"
CONFIG_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/ggnmem"
DATA_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/ggnmem"
STATE_DIR="${XDG_STATE_HOME:-$HOME/.local/state}/ggnmem"

GGNMEM_BIN="$(command -v ggnmem 2>/dev/null || true)"
IN_PATH="yes"
if [ -z "$GGNMEM_BIN" ]; then
    IN_PATH="no"
    if [ -x "$DEFAULT_BIN_DIR/ggnmem" ]; then
        GGNMEM_BIN="$DEFAULT_BIN_DIR/ggnmem"
    fi
fi

DAEMON_BIN="$(command -v ggnmem-daemon 2>/dev/null || true)"
if [ -z "$DAEMON_BIN" ] && [ -x "$DEFAULT_BIN_DIR/ggnmem-daemon" ]; then
    DAEMON_BIN="$DEFAULT_BIN_DIR/ggnmem-daemon"
fi

if [ -z "$GGNMEM_BIN" ]; then
    echo "CLI binary:   [MISSING] 'ggnmem' not found in PATH or $DEFAULT_BIN_DIR"
    echo "Daemon bin:   ${DAEMON_BIN:-[MISSING]}"
    echo ""
    echo "Next steps (user action required):"
    echo "  See references/installation.md to install ggnmem on Linux/WSL."
    exit 1
fi

echo "CLI binary:   [OK] $GGNMEM_BIN (in PATH: $IN_PATH)"
if [ -n "$DAEMON_BIN" ]; then
    echo "Daemon bin:   [OK] $DAEMON_BIN"
else
    echo "Daemon bin:   [WARN] ggnmem-daemon not found in PATH or $DEFAULT_BIN_DIR"
fi

if [ -n "${XDG_RUNTIME_DIR:-}" ]; then
    echo "Runtime dir:  [OK] XDG_RUNTIME_DIR=$XDG_RUNTIME_DIR"
else
    echo "Runtime dir:  [WARN] XDG_RUNTIME_DIR is unset (required for Linux/WSL Unix socket IPC)"
fi

VERSION_OUT="$("$GGNMEM_BIN" version 2>&1 || true)"
VERSION_LINE="$(printf '%s\n' "$VERSION_OUT" | head -n 1)"
echo "Version:      ${VERSION_LINE:-unknown}"

if [ -f "$CONFIG_DIR/config.toml" ]; then
    echo "Config:       [OK] $CONFIG_DIR/config.toml"
else
    echo "Config:       [WARN] $CONFIG_DIR/config.toml not found (using defaults; run 'ggnmem install')"
fi

if [ -f "$DATA_DIR/ggnmem.db" ]; then
    echo "Database:     [OK] $DATA_DIR/ggnmem.db"
else
    echo "Database:     [WARN] $DATA_DIR/ggnmem.db not created yet"
fi

if [ -n "${GGNMEM_BIN}" ]; then
    if STATUS_OUT="$("$GGNMEM_BIN" status 2>&1)"; then
        echo "Daemon IPC:   [OK] running"
        printf '%s\n' "$STATUS_OUT" | sed 's/^/              /'
        DAEMON_RUNNING=1
    else
        echo "Daemon IPC:   [STOPPED] $STATUS_OUT"
        if [ -f "$STATE_DIR/daemon.pid" ]; then
            echo "PID file:     $STATE_DIR/daemon.pid exists (may be stale; check 'ggnmem logs')"
        fi
        DAEMON_RUNNING=0
    fi

    AI_OUT="$("$GGNMEM_BIN" ai status 2>&1 || true)"
    AI_LINE="$(printf '%s\n' "$AI_OUT" | grep -E 'ai_enabled|semantic_search|active model|index progress' || true)"
    if [ -n "$AI_LINE" ]; then
        echo "AI status:"
        printf '%s\n' "$AI_LINE" | sed 's/^/             /'
    fi
fi

if [ "${DAEMON_RUNNING:-0}" -eq 1 ]; then
    exit 0
fi

echo ""
echo "Troubleshooting:"
echo "  - Start the daemon (with user approval): ggnmem start"
echo "  - Run full diagnostics:                  ggnmem doctor"
echo "  - Daemon-free commands still work:       ggnmem semantic, ggnmem explain, ggnmem ask"
exit 2
