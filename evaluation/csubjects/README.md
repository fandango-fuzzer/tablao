# The instrumented C parsers

Each directory holds a production parser's vendored source and a `harness.c` that runs it on the
inputs named on its command line; the comment at the top of each `harness.c` documents its
build. `scripts/build_parsers.sh` compiles every harness with LLVM source-based coverage
(`clang -fprofile-instr-generate -fcoverage-mapping`) into `<name>/<name>_harness`, and
`harness/c_coverage.py` reads the coverage of a suite with `llvm-cov export`, restricted to
the parser's own sources.

## Provenance and licenses

| subject | library | version | upstream | license |
|---------|---------|---------|----------|---------|
| `png/` | libspng (`spng.c`, `spng.h`) | 0.7.4 | github.com/randy408/libspng | BSD-2-Clause |
| `bmp/`, `tga/` | stb_image (`stb_image.h`) | v2.30 | github.com/nothings/stb | Public Domain / MIT |
| `cbor/` | tinycbor (`cborparser.c`, …) | 0.6.0 | github.com/intel/tinycbor | MIT |
| `tar/` | libarchive | 3.8.7 | github.com/libarchive/libarchive | BSD-2-Clause |
| `json/` | cJSON (`cJSON.c`, `cJSON.h`) | 1.7.18 | github.com/DaveGamble/cJSON | MIT |
| `wave/` | dr_wav (`dr_wav.h`) | v0.14.5 (dr_libs commit `fa931f3`) | github.com/mackron/dr_libs | Public Domain (Unlicense) / MIT-0 |
| `xml/` | Expat (`expat/xmlparse.c`, `xmlrole.c`, `xmltok.c` + headers) | 2.6.4 | github.com/libexpat/libexpat (release `R_2_6_4`) | MIT |

Each library keeps its upstream license, and the vendored sources carry the original license
headers. Only the parser source needed to build the harness is vendored.

## Per-subject notes

- png: libspng decodes to RGBA8 so colour-type-specific paths run; links `-lz`.
- bmp, tga: both use the single-header stb_image via `stbi_load_from_memory` (header-only;
  `harness.c` defines `STB_IMAGE_IMPLEMENTATION`).
- cbor: tinycbor's `cborparser.c` + `cborerrorstrings.c`. The CMake-generated
  `tinycbor-export.h` / `tinycbor-version.h` are stubbed (a few `#define`s) since they are not
  part of the parser logic. The harness recursively walks the data item, dispatching per CBOR
  major type.
- tar: libarchive's tar reader. It is an autotools tree regenerated from a vendored tarball
  (the tree itself is gitignored), configured instrumented with every optional
  codec/crypto/xml dep `--without-*`, so no external libs are needed. The harness enables only
  the tar format + none filter, iterates every entry and drains its data.
- wave: dr_wav single header, pinned to dr_libs commit
  `fa931f3285ced10ace628f7f1ac951e1951e7ea6` (tag `wav-0.14.5`; `dr_wav.h` SHA-256
  `c69816d0e0ac6cab3df8bf2f42df451d4531c2bfa34f7d7a69e959e6ed399038`), built with
  `DR_WAV_NO_STDIO`. The harness opens each file with `drwav_init_memory` and decodes every PCM
  frame through the s16, f32 and s32 APIs. It returns nonzero if any input fails to open or any
  read returns fewer than `totalPCMFrameCount` frames.
