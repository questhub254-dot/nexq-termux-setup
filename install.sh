#!/usr/bin/env bash
# Install XENQ from a checked-out source tree into the current Termux prefix.
set -euo pipefail

say() { printf '%s\n' "$*"; }
fail() { printf 'install.sh: %s\n' "$*" >&2; exit 1; }

TERMUX_OS="$(uname -o 2>/dev/null || true)"
if [[ -z "${PREFIX:-}" || ! -d "$PREFIX/bin" || ! -d "$PREFIX/share" || ( "${TERMUX_VERSION:-}" == "" && "$TERMUX_OS" != "Android" && ! -x "$PREFIX/bin/pkg" ) ]]; then
  fail 'Termux was not detected. Run this script inside the Termux app (not a desktop shell).'
fi
if [[ "${PREFIX%/}" != "$PREFIX" || "$PREFIX" == "/" ]]; then
  fail "Unsafe PREFIX value: $PREFIX"
fi

SCRIPT_DIR="$(CDPATH='' cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
if [[ ! -f "$SCRIPT_DIR/xenq_cli/cli.py" || ! -f "$SCRIPT_DIR/xenq_cli/server.py" || ! -f "$SCRIPT_DIR/xenq_cli/__init__.py" ]]; then
  fail 'Run install.sh from the XENQ source checkout; xenq_cli runtime files are missing.'
fi

if ! command -v python >/dev/null 2>&1; then
  say 'Python is missing. Installing Termux package python...'
  if ! command -v pkg >/dev/null 2>&1; then fail 'Termux pkg command is unavailable.'; fi
  pkg install -y python || fail 'Could not install Python with pkg.'
fi
PYTHON="$(command -v python)"
"$PYTHON" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)' || fail 'XENQ requires Python 3.10 or newer.'

INSTALL_ROOT="$PREFIX/share/xenq"
LAUNCHER="$PREFIX/bin/xenq"
mkdir -p "$PREFIX/share" "$PREFIX/bin"
if [[ -L "$INSTALL_ROOT" || -L "$LAUNCHER" ]]; then fail 'Refusing to overwrite an installation path that is a symlink.'; fi
if [[ -e "$INSTALL_ROOT" && ! -d "$INSTALL_ROOT" ]]; then fail 'The XENQ runtime destination exists but is not a directory.'; fi
STAGING="$PREFIX/share/.xenq-install-$$"
BACKUP="$PREFIX/share/.xenq-backup-$$"
LAUNCHER_BACKUP="$PREFIX/bin/.xenq-backup-$$"
for path in "$STAGING" "$BACKUP" "$LAUNCHER_BACKUP"; do
  if [[ -e "$path" || -L "$path" ]]; then fail "Refusing to reuse existing installer path: $path"; fi
done
INSTALL_COMPLETE=0
INSTALL_STARTED=0
cleanup() {
  rm -rf -- "$STAGING"
  if [[ "$INSTALL_COMPLETE" != "1" && "$INSTALL_STARTED" == "1" ]]; then
    if [[ -d "$BACKUP" ]]; then rm -rf -- "$INSTALL_ROOT"; mv -- "$BACKUP" "$INSTALL_ROOT"; else rm -rf -- "$INSTALL_ROOT"; fi
    if [[ -f "$LAUNCHER_BACKUP" ]]; then rm -f -- "$LAUNCHER"; mv -- "$LAUNCHER_BACKUP" "$LAUNCHER"; else rm -f -- "$LAUNCHER"; fi
  fi
}
trap cleanup EXIT INT TERM
mkdir "$STAGING"
mkdir "$STAGING/runtime" "$STAGING/examples" "$STAGING/config"
cp -R "$SCRIPT_DIR/xenq_cli" "$STAGING/runtime/"
if [[ -d "$SCRIPT_DIR/examples" ]]; then cp -R "$SCRIPT_DIR/examples/." "$STAGING/examples/"; fi
cp "$SCRIPT_DIR/TERMUX_INSTALL.md" "$STAGING/" 2>/dev/null || true
cp "$SCRIPT_DIR/CLI_COMMANDS.md" "$STAGING/" 2>/dev/null || true
cp "$SCRIPT_DIR/XENQ_RUNTIME.md" "$STAGING/" 2>/dev/null || true
cp "$SCRIPT_DIR/TROUBLESHOOTING.md" "$STAGING/" 2>/dev/null || true

INSTALL_STARTED=1
if [[ -e "$INSTALL_ROOT" ]]; then mv -- "$INSTALL_ROOT" "$BACKUP"; fi
if [[ -e "$LAUNCHER" ]]; then mv -- "$LAUNCHER" "$LAUNCHER_BACKUP"; fi
mv -- "$STAGING" "$INSTALL_ROOT"
{
  printf '#!%s\n' "$PYTHON"
  cat <<'LAUNCHER_EOF'
import os
import sys
from pathlib import Path

prefix = os.environ.get("PREFIX")
if not prefix:
    print("xenq: PREFIX is not set; launch XENQ from Termux.", file=sys.stderr)
    raise SystemExit(2)
home = Path(prefix) / "share" / "xenq"
os.environ["XENQ_HOME"] = str(home)
sys.path.insert(0, str(home / "runtime"))
from xenq_cli.cli import main

raise SystemExit(main())
LAUNCHER_EOF
} > "$LAUNCHER"
chmod 755 "$LAUNCHER"

if ! "$LAUNCHER" --version >/dev/null; then
  fail 'Installation verification failed; runtime files were rolled back where possible.'
fi
rm -rf -- "$BACKUP"
rm -f -- "$LAUNCHER_BACKUP"
INSTALL_COMPLETE=1
trap - EXIT INT TERM
say "XENQ Runtime v$("$LAUNCHER" --version | awk '{print $3}') installed."
say "Command: $LAUNCHER"
say 'Try: xenq help'
say 'You can now close Termux and run xenq from any directory.'
