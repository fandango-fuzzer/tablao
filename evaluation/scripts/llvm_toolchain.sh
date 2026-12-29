# Locate and check the LLVM toolchain of the instrumented C parsers and the differential drivers.
#
# Sourced by scripts/build_parsers.sh and harness/differential/build.sh. clang, llvm-cov and
# llvm-profdata must come from one toolchain (the profile format is version-specific), so
# detection works per directory. LLVM=/path/to/llvm/bin wins (the Dockerfile sets it);
# otherwise the first complete directory of: Homebrew (Apple silicon, then Intel),
# /usr/lib/llvm-$LLVM_VERSION, the newest other /usr/lib/llvm-*, then `llvm-config --bindir`.

LLVM_VERSION="${LLVM_VERSION:-18}"

_llvm_complete() {  # _llvm_complete <dir>: does <dir> hold all three tools?
  [ -x "$1/clang" ] && [ -x "$1/llvm-cov" ] && [ -x "$1/llvm-profdata" ]
}

find_llvm() {  # print the LLVM bin directory to use (the Homebrew default if none is found)
  if [ -n "${LLVM:-}" ]; then
    echo "$LLVM"
    return
  fi
  local dir
  for dir in /opt/homebrew/opt/llvm/bin /usr/local/opt/llvm/bin "/usr/lib/llvm-$LLVM_VERSION/bin" \
             $(ls -d /usr/lib/llvm-*/bin 2>/dev/null | sort -t- -k2 -rn) \
             "$(llvm-config --bindir 2>/dev/null)"; do
    if [ -n "$dir" ] && _llvm_complete "$dir"; then
      echo "$dir"
      return
    fi
  done
  echo /opt/homebrew/opt/llvm/bin
}

check_llvm() {  # check_llvm <bin>: can this toolchain link a coverage-instrumented binary?
  local bin="$1" tool probe status=0 version="$LLVM_VERSION"
  case "$bin" in
    /usr/lib/llvm-*/bin) version="${bin#/usr/lib/llvm-}"; version="${version%/bin}" ;;
  esac
  for tool in clang llvm-cov llvm-profdata; do
    if [ ! -x "$bin/$tool" ]; then
      echo "No $tool in $bin. Install LLVM or set LLVM=/path/to/llvm/bin." >&2
      return 1
    fi
  done
  probe="$(mktemp -d)"
  if ! echo 'int main(void) { return 0; }' \
      | "$bin/clang" -fprofile-instr-generate -fcoverage-mapping -x c - -o "$probe/probe" \
          2>"$probe/err"; then
    echo "$bin/clang cannot link a coverage-instrumented binary:" >&2
    sed 's/^/    /' "$probe/err" >&2
    echo "  The LLVM profile runtime is probably missing" \
         "(Debian/Ubuntu: libclang-rt-$version-dev; Fedora: compiler-rt)." >&2
    status=1
  fi
  rm -rf "$probe"
  return "$status"
}
