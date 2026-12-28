#!/bin/sh
set -eu
TRACE_ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
if [ -x "$TRACE_ROOT/backend/.venv/bin/python" ]; then
  exec "$TRACE_ROOT/backend/.venv/bin/python" "$TRACE_ROOT/scripts/environment.py" "$@"
fi
if command -v python3.12 >/dev/null 2>&1; then
  exec python3.12 "$TRACE_ROOT/scripts/environment.py" "$@"
fi
if [ "${1:-}" != setup ]; then
  echo 'Python 3.12 environment missing. Run sh setup.sh first.' >&2
  exit 1
fi
if ! command -v uv >/dev/null 2>&1 && [ ! -x "$HOME/.local/bin/uv" ]; then
  mkdir -p "$TRACE_ROOT/.tooling/setup"
  curl -fLsS https://astral.sh/uv/install.sh -o "$TRACE_ROOT/.tooling/setup/install-uv.sh"
  sh "$TRACE_ROOT/.tooling/setup/install-uv.sh"
fi
PATH="$HOME/.local/bin:$PATH"
export PATH
uv python install 3.12
TRACE_PYTHON=$(uv python find 3.12)
exec "$TRACE_PYTHON" "$TRACE_ROOT/scripts/environment.py" "$@"
