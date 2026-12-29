#!/usr/bin/env bash
# The Python environments of the evaluation:
#
#   .venv                     the engine (Fandango 1.3.2 with Tablao, vendored in ./fandango),
#                             the harness and the analysis
#   build/differential/venv   the Python implementations of the differential testing
#
# The native components (instrumented parsers, the implementations in other languages) are
# built by ./build.sh. PYTHON selects the interpreter (3.12 or later; the image uses 3.14).
set -euo pipefail
cd "$(dirname "$0")"

PYTHON="${PYTHON:-python3}"
if ! "$PYTHON" -c 'import sys; sys.exit(sys.version_info < (3, 12))' 2>/dev/null; then
  echo "Python 3.12 or later is required; set PYTHON=python3.x" >&2
  exit 1
fi

echo "== .venv: the engine, the harness and the analysis"
"$PYTHON" -m venv .venv
.venv/bin/python -m pip install --quiet --upgrade pip
.venv/bin/python -m pip install --quiet -c requirements-lock.txt -e ../fandango -r requirements.txt

echo "== build/differential/venv: the Python implementations"
mkdir -p build/differential
"$PYTHON" -m venv build/differential/venv
build/differential/venv/bin/python -m pip install --quiet --upgrade pip
build/differential/venv/bin/python -m pip install --quiet --only-binary=:all: \
    -r harness/differential/requirements.txt

echo "Python environments ready. Next: ./build.sh, then ./evaluate.sh check"
