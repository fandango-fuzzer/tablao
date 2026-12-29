#!/usr/bin/env bash
# Build the instrumented C parsers whose coverage the evaluation measures (harness/c_coverage.py):
# one harness per parser, csubjects/<name>/<name>_harness, compiled from the vendored sources with
# LLVM source-based coverage (-fprofile-instr-generate -fcoverage-mapping). Each harness's recipe
# is in csubjects/<name>/harness.c and csubjects/README.md lists the sources.
#
# Requires an LLVM toolchain with its profile runtime (clang, llvm-profdata and llvm-cov of one
# version; scripts/llvm_toolchain.sh finds it, LLVM=/path/to/llvm/bin overrides).
set -euo pipefail
cd "$(dirname "$0")/.."
source scripts/llvm_toolchain.sh
LLVM="$(find_llvm)"
if ! check_llvm "$LLVM"; then
  echo "No complete LLVM toolchain found; install one or set LLVM=/path/to/llvm/bin." >&2
  exit 1
fi
echo "Using LLVM toolchain: $LLVM"
cd csubjects
CC="$LLVM/clang"
FLAGS="-fprofile-instr-generate -fcoverage-mapping -O0 -g"

build() {  # build <subdir> <clang args...>
  local d="$1"; shift
  echo "== $d =="
  if ( cd "$d" && eval "$CC $FLAGS $*" ); then
    echo "  ok"
  else
    echo "  FAILED: $d harness compilation" >&2
    exit 1
  fi
}

# Single-source and header-only parsers, built straight from the vendored sources.
build bmp     "harness.c -lm -o bmp_harness"
build tga     "harness.c -lm -o tga_harness"
build png     "spng.c harness.c -lz -lm -o png_harness"
build cbor    "cborparser.c cborerrorstrings.c harness.c -o cbor_harness"

# tar: libarchive is an autotools tree with NO external deps: every optional
# codec/crypto/xml lib is --without-*. We build only the static lib (make libarchive.la). The tar
# reader REJECTS a bad header checksum, so the checksum construction is load-bearing.
# Needs csubjects/tar/libarchive.tar.gz (libarchive-3.8.7) or an extracted tree.
TAR=tar
if [ ! -f "$TAR/libarchive-3.8.7/.libs/libarchive.a" ]; then
  if [ ! -d "$TAR/libarchive-3.8.7" ] && [ -f "$TAR/libarchive.tar.gz" ]; then
    tar -C "$TAR" -xzf "$TAR/libarchive.tar.gz"
  fi
  if [ -d "$TAR/libarchive-3.8.7" ]; then
    ( cd "$TAR/libarchive-3.8.7" \
        && CC="$CC" CFLAGS="$FLAGS" LDFLAGS="-fprofile-instr-generate" \
           ./configure --disable-shared --enable-static \
                       --without-zlib --without-bz2lib --without-lzma --without-lz4 \
                       --without-zstd --without-lzo2 --without-openssl --without-mbedtls \
                       --without-nettle --without-xml2 --without-expat --without-libb2 \
                       --without-iconv --without-cng --disable-acl --disable-xattr \
                       --disable-bsdtar --disable-bsdcpio --disable-bsdcat --disable-bsdunzip \
                       >/tmp/libarchive_conf.log 2>&1 \
        && make -j4 libarchive.la >/tmp/libarchive_make.log 2>&1 ) \
      || { echo "  libarchive build FAILED (see /tmp/libarchive_conf.log /tmp/libarchive_make.log)" >&2; exit 1; }
  else
    echo "  tar: need csubjects/tar/libarchive.tar.gz (libarchive-3.8.7) from" \
         "https://github.com/libarchive/libarchive/releases/download/v3.8.7/libarchive-3.8.7.tar.gz" >&2
  fi
fi
if [ -f "$TAR/libarchive-3.8.7/.libs/libarchive.a" ]; then
  build tar "harness.c -I libarchive-3.8.7/libarchive libarchive-3.8.7/.libs/libarchive.a -o tar_harness"
else
  echo "== tar: SKIPPED (no libarchive.a) =="
fi

# json: cJSON 1.7.18 (single source, MIT).
build json    "cJSON.c harness.c -lm -o json_harness"

# wave: dr_wav v0.14.5, single header pinned to dr_libs commit
# fa931f3285ced10ace628f7f1ac951e1951e7ea6 (see csubjects/README.md).
build wave    "harness.c -lm -o wave_harness"

# xml: Expat 2.6.4 core (xmlparse.c, xmlrole.c, xmltok.c) vendored
# in csubjects/xml/expat with a hand-written minimal expat_config.h; no external deps.
build xml     "-I expat expat/xmlparse.c expat/xmlrole.c expat/xmltok.c harness.c -o xml_harness"

for subject in png bmp tga cbor tar json wave xml; do
  if [ ! -x "$subject/${subject}_harness" ]; then
    echo "Missing instrumented harness: $subject/${subject}_harness" >&2
    exit 1
  fi
done

echo "done."
