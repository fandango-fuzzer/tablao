#!/usr/bin/env bash
# Build every native component of the evaluation (run ./setup.sh first):
#
#   instrumented C parsers        csubjects/<name>/<name>_harness   scripts/build_parsers.sh
#   differential implementations  build/differential                harness/differential/
#
# The Dockerfile lists the system packages these need (Debian); on macOS the same come from
# Homebrew. JOBS sets the parallelism of the differential builds.
set -euo pipefail
cd "$(dirname "$0")"

scripts/build_parsers.sh
.venv/bin/python -I harness/differential/fetch.py
harness/differential/build.sh
