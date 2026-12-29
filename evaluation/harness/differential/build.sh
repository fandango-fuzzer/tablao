#!/usr/bin/env bash
# Build the drivers of the differential harness into build/differential/bin.
#
#   harness/differential/build.sh            # everything
#   harness/differential/build.sh c go       # only some groups: c, libs, go, rust, java, json,
#                                            # data, godata, rsdata, node, xml, media
#
# Sources come from csubjects/ (the vendored parsers) and from build/differential/src/, which
# harness/differential/fetch.py fills with pinned, checksummed downloads. C libraries are built
# with AddressSanitizer and UndefinedBehaviorSanitizer (UB stops the process, so the report is
# charged to the input that caused it). UBSan's `function` check is off: Wuffs dispatches
# through deliberately type-punned function pointers, which it reports on every input.
# Libraries taken from the system (libgd, gdk-pixbuf, json-c, simdjson; Debian packages in the
# Docker image, Homebrew on macOS) are found with pkg-config and are not instrumented; only
# their drivers are. JOBS bounds make's parallelism.
set -euo pipefail
cd "$(dirname "$0")/../.."
ROOT="$PWD"
B="$ROOT/build/differential"
SRC="$B/src"
OBJ="$B/obj"
BIN="$B/bin"
DRV="$ROOT/harness/differential/drivers"
JOBS="${JOBS:-2}"
mkdir -p "$OBJ" "$BIN"

source scripts/llvm_toolchain.sh
LLVM="$(find_llvm)"
CC="$LLVM/clang"
SAN="-fsanitize=address,undefined -fno-sanitize=function -fno-sanitize-recover=undefined"
SAN="$SAN -fno-omit-frame-pointer -g -O1"
if command -v brew >/dev/null; then  # keg-only formulae are outside pkg-config's default path
  BREW="$(brew --prefix)"
  for keg in json-c simdjson gd; do
    PKG_CONFIG_PATH="$BREW/opt/$keg/lib/pkgconfig:${PKG_CONFIG_PATH:-}"
  done
  export PKG_CONFIG_PATH
fi
# Homebrew's keg first: on macOS /usr/bin/javac is a stub without a system JDK.
JAVAC="${BREW:-/opt/homebrew}/opt/openjdk/bin/javac"
[ -x "$JAVAC" ] || JAVAC="$(command -v javac)"
ICONV=()
[ "$(uname)" = Darwin ] && ICONV=(-liconv)  # glibc includes iconv
LOG="$B/build.$(date +%Y%m%d-%H%M%S).$$.log"

step() {  # step <name> <command...>: run quietly, keep the output in build.log
  local name="$1"; shift
  echo "== $name"
  if ! "$@" >>"$LOG" 2>&1; then
    echo "   FAILED: $name (see $LOG)" >&2
    return 1
  fi
}

cc_driver() {  # cc_driver <binary> <clang args...>
  local out="$1"; shift
  step "$out" "$CC" $SAN -I "$DRV" "$@" -o "$BIN/$out"
}

build_c() {
  cc_driver stb_image -I csubjects/tga "$DRV/img_stb.c" -lm
  cc_driver libspng -I csubjects/png csubjects/png/spng.c "$DRV/img_spng.c" -lz -lm
  cc_driver lodepng -I "$SRC/lodepng" "$SRC/lodepng/lodepng.c" "$DRV/img_lodepng.c"
  cc_driver wuffs -I "$SRC/wuffs" "$DRV/img_wuffs.c" -lm
  cc_driver tinycbor -I csubjects/cbor csubjects/cbor/cborparser.c \
    csubjects/cbor/cborerrorstrings.c "$DRV/cbor_tinycbor.c" -lm
  cc_driver qcbor -I "$SRC/qcbor/inc" "$SRC/qcbor/src/UsefulBuf.c" "$SRC/qcbor/src/qcbor_decode.c" \
    "$SRC/qcbor/src/ieee754.c" "$SRC/qcbor/src/qcbor_err_to_str.c" "$DRV/cbor_qcbor.c" -lm
  cc_driver microtar -I "$SRC/microtar" "$SRC/microtar/microtar.c" "$DRV/tar_microtar.c"
  # shellcheck disable=SC2046
  cc_driver libgd "$DRV/img_gd.c" $(pkg-config --cflags --libs gdlib)
  # shellcheck disable=SC2046
  cc_driver gdk-pixbuf "$DRV/img_gdkpixbuf.c" $(pkg-config --cflags --libs gdk-pixbuf-2.0)
}

# JSON: these drivers were checked on the public conformance suite JSONTestSuite
# (scripts/conformance/differential_conformance.py).
build_json() {
  cc_driver cjson -I csubjects/json csubjects/json/cJSON.c "$DRV/json_cjson.c" -lm
  cc_driver yyjson -I "$SRC/yyjson" "$SRC/yyjson/yyjson.c" "$DRV/json_yyjson.c"
  # shellcheck disable=SC2046
  cc_driver json-c "$DRV/json_jsonc.c" $(pkg-config --cflags --libs json-c)
  # shellcheck disable=SC2046
  step simdjson "$LLVM/clang++" $SAN -std=c++17 "$DRV/json_simdjson.cpp" \
    $(pkg-config --cflags --libs simdjson) -o "$BIN/simdjson"
}

cmake_lib() {  # cmake_lib <name> <cmake args...>
  local name="$1"; shift
  step "$name (cmake)" cmake -S "$SRC/$name" -B "$OBJ/$name" -DCMAKE_C_COMPILER="$CC" \
    -DCMAKE_BUILD_TYPE=Debug -DCMAKE_C_FLAGS="$SAN" -DBUILD_SHARED_LIBS=OFF "$@"
  step "$name (make)" cmake --build "$OBJ/$name" -j "$JOBS"
}

autotools_lib() {  # autotools_lib <dir> <tarball> <make target> <configure args...>
  local dir="$1" tarball="$2" target="$3"; shift 3
  if [ ! -f "$OBJ/$dir/.libs/$target.a" ]; then
    rm -rf "$OBJ/$dir"
    mkdir -p "$OBJ/$dir"
    tar -C "$OBJ/$dir" --strip-components 1 -xzf "$tarball"
    ( cd "$OBJ/$dir" && step "$dir (configure)" env CC="$CC" CFLAGS="$SAN" LDFLAGS="$SAN" \
        ./configure --disable-shared --enable-static "$@" \
      && step "$dir (make)" make -j "$JOBS" "$target.la" )
  fi
}

build_libs() {
  cmake_lib libpng -DPNG_SHARED=OFF -DPNG_TESTS=OFF -DPNG_TOOLS=OFF -DPNG_FRAMEWORK=OFF
  cc_driver libpng -I "$SRC/libpng" -I "$OBJ/libpng" "$DRV/img_libpng.c" \
    "$OBJ/libpng/libpng16d.a" -lz -lm

  cmake_lib libcbor -DWITH_TESTS=OFF -DWITH_EXAMPLES=OFF -DSANITIZE=OFF
  cc_driver libcbor -I "$SRC/libcbor/src" -I "$OBJ/libcbor" -I "$OBJ/libcbor/src" "$DRV/cbor_libcbor.c" \
    "$OBJ/libcbor/src/libcbor.a" -lm

  autotools_lib libarchive csubjects/tar/libarchive.tar.gz libarchive \
    --without-zlib --without-bz2lib --without-lzma --without-lz4 --without-zstd \
    --without-lzo2 --without-openssl --without-mbedtls --without-nettle --without-xml2 \
    --without-expat --without-libb2 --without-iconv --without-cng --disable-acl \
    --disable-xattr --disable-bsdtar --disable-bsdcpio --disable-bsdcat --disable-bsdunzip
  cc_driver libarchive -I "$OBJ/libarchive/libarchive" "$DRV/tar_libarchive.c" \
    "$OBJ/libarchive/.libs/libarchive.a"
}

build_go() {
  export GOMODCACHE="$B/go/mod" GOCACHE="$B/go/cache" GOPATH="$B/go/path"
  export GOFLAGS=-modcacherw GOTOOLCHAIN=local
  ( cd "$DRV/go" && step godiff go build -trimpath -o "$BIN/godiff" . )
}

build_rust() {
  export CARGO_HOME="$B/cargo/home" CARGO_TARGET_DIR="$B/cargo/target"
  local locked=()
  [ -f "$DRV/rust/Cargo.lock" ] && locked=(--locked)
  ( cd "$DRV/rust" && step rsdiff cargo build --release ${locked[@]+"${locked[@]}"} -j "$JOBS" )
  cp "$CARGO_TARGET_DIR/release/rsdiff" "$BIN/rsdiff"
}

build_java() {
  mkdir -p "$B/java"
  step ImageIODriver "$JAVAC" -d "$B/java" "$DRV/java/ImageIODriver.java"
}

# JSON: the further implementations (harness/differential/json_policy.py). Like the group
# above, checked on a conformance suite and hand-built files.
cxx_driver() {  # cxx_driver <binary> <clang++ args...>
  local out="$1"; shift
  step "$out" "$LLVM/clang++" $SAN -std=c++17 -I "$DRV" "$@" -o "$BIN/$out"
}

build_data() {
  cmake_lib jansson -DJANSSON_BUILD_DOCS=OFF -DJANSSON_WITHOUT_TESTS=ON \
    -DJANSSON_EXAMPLES=OFF -DJANSSON_BUILD_SHARED_LIBS=OFF
  cc_driver jansson -I "$OBJ/jansson/include" "$DRV/json_jansson.c" \
    "$(find "$OBJ/jansson" -name 'libjansson*.a' | head -1)" -lm
  cxx_driver nlohmann-json -I "$SRC/nlohmann-json" "$DRV/json_nlohmann.cpp"
  cxx_driver rapidjson -I "$SRC/rapidjson/include" "$DRV/json_rapidjson.cpp"
}

build_godata() {
  export GOMODCACHE="$B/go/mod" GOCACHE="$B/go/cache" GOPATH="$B/go/path"
  export GOFLAGS=-modcacherw GOTOOLCHAIN=local
  ( cd "$DRV/godata" && step godata go build -trimpath -o "$BIN/godata" . )
}

build_rsdata() {
  export CARGO_HOME="$B/cargo/home" CARGO_TARGET_DIR="$B/cargo/target-rsdata"
  ( cd "$DRV/rsdata" && step rsdata cargo build --release --locked -j "$JOBS" )
  cp "$CARGO_TARGET_DIR/release/rsdata" "$BIN/rsdata"
}

build_node() {  # npm packages from the lock file, without install scripts
  mkdir -p "$B/node"
  cp "$DRV/node/package.json" "$DRV/node/package-lock.json" "$B/node/"
  ( cd "$B/node" && step "node packages" npm ci --ignore-scripts --no-audit --no-fund )
}

# XML: these drivers were checked on the W3C XML Conformance Test Suite and hand-built files.
# The Go driver is part of godiff (the go group); the Rust ones are a crate of their own
# (drivers/rust-xml), so their lock file is separate.
build_xml() {
  local x=csubjects/xml/expat
  cc_driver xml_expat -I "$x" "$x/xmlparse.c" "$x/xmlrole.c" "$x/xmltok.c" "$DRV/xml_expat.c"
  cmake_lib libxml2 -DLIBXML2_WITH_PYTHON=OFF -DLIBXML2_WITH_PROGRAMS=OFF \
    -DLIBXML2_WITH_TESTS=OFF -DLIBXML2_WITH_ICONV=ON -DLIBXML2_WITH_HTTP=OFF \
    -DLIBXML2_WITH_ICU=OFF -DLIBXML2_WITH_THREADS=OFF -DLIBXML2_WITH_MODULES=OFF
  cc_driver xml_libxml2 -I "$SRC/libxml2/include" -I "$OBJ/libxml2" "$DRV/xml_libxml2.c" \
    "$OBJ/libxml2/libxml2.a" ${ICONV[@]+"${ICONV[@]}"} -lm
  step xml_pugixml "$LLVM/clang++" $SAN -std=c++17 -I "$DRV" -I "$SRC/pugixml/src" \
    "$SRC/pugixml/src/pugixml.cpp" "$DRV/xml_pugixml.cpp" -o "$BIN/xml_pugixml"
  step xml_tinyxml2 "$LLVM/clang++" $SAN -std=c++17 -I "$DRV" -I "$SRC/tinyxml2" \
    "$SRC/tinyxml2/tinyxml2.cpp" "$DRV/xml_tinyxml2.cpp" -o "$BIN/xml_tinyxml2"
  ( export CARGO_HOME="$B/cargo/home" CARGO_TARGET_DIR="$B/cargo/target-xml"
    cd "$DRV/rust-xml" && step rsxml cargo build --release --locked -j "$JOBS" \
    && cp "$CARGO_TARGET_DIR/release/rsxml" "$BIN/rsxml" )
  mkdir -p "$B/java"
  step XmlDriver "$JAVAC" -d "$B/java" "$DRV/java/XmlDriver.java"
}

# WAVE (group `media`): these drivers were checked on the decoders' own test files, public
# sample files and hand-built files. libsndfile is built from its release (fetch.py) with the
# sanitizers; the Go and Rust drivers are modules of their own (drivers/gomedia,
# drivers/rsmedia), apart from drivers/go and drivers/rust.
build_media() {
  # dr_wav converts samples by shifting negative values left (drwav_u8_to_s32,
  # drwav_s16_to_s32), undefined in C; UBSan would stop on every 8- and 16-bit file with a
  # negative sample, so its shift-base check is off for this driver.
  cc_driver wave_drwav -fno-sanitize=shift-base -I csubjects/wave "$DRV/wave_drwav.c" -lm
  cmake_lib libsndfile -DENABLE_EXTERNAL_LIBS=OFF -DENABLE_MPEG=OFF -DBUILD_PROGRAMS=OFF \
    -DBUILD_EXAMPLES=OFF -DBUILD_TESTING=OFF -DENABLE_CPACK=OFF -DINSTALL_MANPAGES=OFF \
    -DENABLE_PACKAGE_CONFIG=OFF -DINSTALL_PKGCONFIG_MODULE=OFF \
    -DCMAKE_POLICY_VERSION_MINIMUM=3.5
  cc_driver wave_sndfile -I "$SRC/libsndfile/include" -I "$OBJ/libsndfile/include" \
    "$DRV/wave_sndfile.c" "$OBJ/libsndfile/libsndfile.a" -lm
  ( export GOMODCACHE="$B/go/mod" GOCACHE="$B/go/cache" GOPATH="$B/go/path" \
      GOFLAGS=-modcacherw GOTOOLCHAIN=local
    cd "$DRV/gomedia" && step gomedia go build -trimpath -o "$BIN/gomedia" . )
  ( export CARGO_HOME="$B/cargo/home" CARGO_TARGET_DIR="$B/cargo/target-media"
    cd "$DRV/rsmedia" && step rsmedia cargo build --release --locked -j "$JOBS" \
      && cp "$CARGO_TARGET_DIR/release/rsmedia" "$BIN/rsmedia" )
  mkdir -p "$B/java"
  step MediaDriver "$JAVAC" -d "$B/java" "$DRV/java/MediaDriver.java"
}

main() {
  local groups=("$@") status=0
  [ ${#groups[@]} -eq 0 ] && groups=(c libs go rust java json data godata rsdata node xml media)
  echo "log: $LOG"
  for group in "${groups[@]}"; do
    "build_$group" || status=1
  done
  return $status
}

# One line, so bash has read everything it will run before it starts building.
main "$@"; exit $?
