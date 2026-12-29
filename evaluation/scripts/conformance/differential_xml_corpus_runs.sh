#!/usr/bin/env bash
# The corpus runs of XML (sample files, the W3C suite and hand-built files only; no generator
# output), with the check against the W3C suite's expected values.
#
#   scripts/conformance/differential_xml_corpus_runs.sh [output directory, default data/differential/corpus]
set -euo pipefail
cd "$(dirname "$0")/../.."
OUT="${1:-data/differential/corpus}"
PY="${PYTHON:-.venv/bin/python}"
C=build/differential/corpus
mkdir -p "$OUT"
nice -n 10 "$PY" scripts/conformance/differential_xml_corpora.py
for group in valid dtd notwf notwf-dtd; do
  nice -n 10 "$PY" -m harness.differential.run --format xml --corpus "$C/xml/$group" \
    --output "$OUT/xml-$group.json"
done
nice -n 10 "$PY" scripts/conformance/differential_xml_w3c_check.py --output "$OUT/xml-w3c-expected.json"
