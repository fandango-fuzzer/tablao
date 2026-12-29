#!/usr/bin/env bash
# Run the evaluation: check, smoke, full, tables [DIR], or defects [DIR].
set -euo pipefail
cd "$(dirname "$0")"

PY=${PYTHON:-.venv/bin/python}
export PYTHONPATH="$PWD/../fandango/src:$PWD${PYTHONPATH:+:$PYTHONPATH}"

default_workers() {  # one per core but one, and at most one per 5 GB of memory
  local cores memory_kb quota period limit cgroup=${CGROUP_ROOT:-/sys/fs/cgroup}
  cores=$(nproc 2>/dev/null || sysctl -n hw.ncpu)
  memory_kb=$(awk '/^MemTotal:/ {print $2}' /proc/meminfo 2>/dev/null ||
              echo $(($(sysctl -n hw.memsize) / 1024)))
  # A cgroup's CPU quota (cores rounded up) and memory limit, as docker --cpus and --memory
  # set them, which nproc and /proc/meminfo do not show.
  if [ -r "$cgroup/cpu.max" ] && read -r quota period < "$cgroup/cpu.max" &&
     [ "$quota" != max ] && [ "${period:-0}" -gt 0 ]; then
    quota=$(((quota + period - 1) / period))
    [ "$quota" -lt "$cores" ] && cores=$quota
  fi
  if [ -r "$cgroup/memory.max" ] && read -r limit < "$cgroup/memory.max" &&
     [ "$limit" != max ]; then
    limit=$((limit / 1024))
    [ "$limit" -lt "$memory_kb" ] && memory_kb=$limit
  fi
  local workers=$((cores - 1)) by_memory=$((memory_kb / (5 * 1024 * 1024)))
  [ "$by_memory" -lt "$workers" ] && workers=$by_memory
  [ "$workers" -lt 1 ] && workers=1
  echo "$workers"
}
export WORKERS=${WORKERS:-$(default_workers)}
echo "workers: $WORKERS"
status=0

defects() {  # defects <campaign directory> [--allow-missing]: RQ4's implementations
  local out="$1"; shift
  [ -d "$out/p1" ] || return 0
  "$PY" scripts/defects.py "$out/p1" --workers "$WORKERS" "$@" || status=1
}

refused() {  # refused <status>: stop when the campaign refused the output folder (status 3)
  [ "$1" -eq 3 ] && exit 3
  status=1
}

specs() {  # specs <campaign directory> [--quick|--smoke]: the specification variants
  local out="$1"; shift
  [ -d "$out/p1" ] || return 0
  "$PY" scripts/specrq.py "$out" --jobs "$WORKERS" "$@" || status=1
}

peach_runs() {  # peach_runs <campaign directory> <subjects> <seeds> <seconds>
  local out="$1" subjects="$2" seeds="$3" seconds="$4" test subject
  local express_args=()
  if [ "$mode" = smoke ]; then express_args=(--smoke); fi
  mkdir -p "$out/peach"
  if [ ! -f "$out/peach/EXPRESS.ok" ]; then
    if PYTHONPATH=. "$PY" peach/express.py "${express_args[@]}" > "$out/peach/EXPRESS.txt"; then
      touch "$out/peach/EXPRESS.ok"
    else
      status=1
    fi
  fi
  for test in Free; do
    for subject in $subjects; do
      PYTHONPATH=. "$PY" peach/run.py "$subject" --test "$test" --seeds "$seeds" \
          --seconds "$seconds" --workers "$WORKERS" --out "$out/peach/$test" || status=1
    done
  done
}

tables() {  # tables <campaign directory>: the analysis and the figures, then the tables
  local out="$1" peach="$1/peach" test lower figure
  if [ ! -d "$peach/Free" ]; then
    echo "missing Peach runs under $peach/Free" >&2
    return 1
  fi
  triage=()
  [ -f data/triage.json ] && triage=(--triage data/triage.json)
  "$PY" scripts/analyze.py --campaign "$out" --output "$out/analysis" --quiet \
      --workers "$WORKERS" ${triage[@]+"${triage[@]}"}
  for test in Free; do
    lower=$(printf '%s' "$test" | tr '[:upper:]' '[:lower:]')
    "$PY" peach/analyze.py "$peach/$test" --campaign "$out" \
        --prefix "rq2/peach/$lower" > "$peach/$test/ANALYSIS.md"
    "$PY" peach/coverage.py "$peach/$test" --campaign "$out" --workers "$WORKERS" \
        --prefix "rq2/peach/$lower"
  done
  "$PY" peach/branches.py "$peach/Free" "$peach/Free/branches-numbers.tex"
  "$PY" scripts/figures.py "$out/analysis/DECISION.json" --output "$out/analysis/figures" \
      --peach "$peach/Free/RQ2-peach.json"
  "$PY" scripts/paper_figures.py "$out/analysis/DECISION.json" \
      "$out/analysis/paper/figures" "$peach/Free/RQ2-peach.json"
  "$PY" scripts/bug_catalog.py ../BUGS.md --output "$out/analysis/paper"
  "$PY" scripts/paper.py "$out/analysis" --peach "$peach" \
      --catalog "$out/analysis/paper/bugs-numbers.tex"
  for figure in eval_discovery eval_codeclasses eval_ablation; do
    if [ ! -s "$out/analysis/paper/figures/$figure.pdf" ]; then
      echo "missing paper figure: $figure.pdf" >&2
      return 1
    fi
  done
  "$PY" scripts/paper_tables.py "$out/analysis/paper"
  # A new campaign can miss a claim by chance or on a slower machine; the paper's must not.
  "$PY" scripts/claims.py "$out" || [ "$mode" = full ] || status=1
  "$PY" scripts/render_assets.py "$out/analysis/paper"
  echo "Paper outputs: $out/analysis/paper"
}

peach_defects() {
  local out="$1" seeds="$2" subjects="$3"
  "$PY" peach/rq4.py all --peach "$out/peach/Free" --campaign "$out" \
      --seeds "$seeds" --subjects "$subjects" \
      --workers "$WORKERS" || status=1
}

mode=${1:?usage: ./evaluate.sh check|tables [DIR]|defects [DIR]|smoke|full}
case "$mode" in
  check)
    "$PY" scripts/check.py ;;
  tables)
    out=${2:-results/campaign}
    tables "$out" ;;
  defects)
    out=${2:-results/campaign}
    defects "$out"
    peach_defects "$out" "${PEACH_SEEDS:-0-29}" "bmp_large,cbor_large,json_large,png_large,tar_large,tga_large,wave_large,xml_large"
    tables "$out" ;;
  smoke)
    out=${OUT:-results/smoke}
    "$PY" scripts/campaign.py all --smoke --out "$out" --workers "$WORKERS" || refused $?
    specs "$out" --smoke
    defects "$out" --allow-missing
    peach_runs "$out" "bmp_large cbor_large json_large png_large tar_large tga_large wave_large xml_large" \
        "${PEACH_SEEDS:-0-1}" "${PEACH_SECONDS:-5}"
    peach_defects "$out" "${PEACH_SEEDS:-0-1}" "bmp_large,cbor_large,json_large,png_large,tar_large,tga_large,wave_large,xml_large"
    tables "$out" ;;
  full)
    out=${OUT:-results/full}
    "$PY" scripts/campaign.py all --out "$out" --workers "$WORKERS" || refused $?
    specs "$out"
    defects "$out"
    peach_runs "$out" "bmp_large cbor_large json_large png_large tar_large tga_large wave_large xml_large" \
        "${PEACH_SEEDS:-0-29}" "${PEACH_SECONDS:-600}"
    peach_defects "$out" "${PEACH_SEEDS:-0-29}" "bmp_large,cbor_large,json_large,png_large,tar_large,tga_large,wave_large,xml_large"
    tables "$out" ;;
  *)
    echo "unknown mode $mode (check, tables, defects, smoke or full)" >&2
    exit 2 ;;
esac
if [ "$mode" = smoke ] || [ "$mode" = full ]; then
  "$PY" scripts/manifest.py --output "$out/MANIFEST.json"
  "$PY" scripts/verify.py "$out" --mode "$mode" || status=1
fi
exit "$status"
