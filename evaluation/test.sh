#!/usr/bin/env bash
# Run the test suite: the engine (tests/tablao) and the harness, scripts and subjects (tests/).
# Tests that need a component ./build.sh builds are skipped where it is missing. Extra
# arguments go to pytest, e.g. ./test.sh tests/tablao -q
set -euo pipefail
cd "$(dirname "$0")"

if [ ! -x .venv/bin/python ]; then
  echo "No .venv: run ./setup.sh first." >&2
  exit 1
fi
# Test this checkout's engine, even if another Fandango is installed in .venv.
export PYTHONPATH="$PWD/../fandango/src:$PWD${PYTHONPATH:+:$PYTHONPATH}"
if [ $# -eq 0 ]; then
  set -- tests -q
fi
exec .venv/bin/python -m pytest "$@"
