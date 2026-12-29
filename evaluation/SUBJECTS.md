# Subjects

A subject is one input specification together with everything that judges the inputs generated
from it. Each is a `FormatSpec` in `harness/formats/<name>.py`:

- **specification**: `specs/<name>.fan`, a Fandango grammar with Python constraints, written to
  describe the valid inputs of a bounded part of the format, not to name classes;
- **oracle**: a validity check that shares no code with the parser or the specification (a
  reference decoder, a structural check, or both), which also rejects every input that breaks a
  MUST-level rule of the format's standard (`harness/strict`, which names each rule and its
  source);
- **labeller**: reads the declared class of a valid input from its bytes (colour type, bit depth
  and interlace method for PNG; the first member's type for TAR); it shares no code with the
  specification, and it is what the evaluation counts classes with;
- **parser**: a production C parser in `csubjects/`, instrumented for LLVM source-based coverage
  (`scripts/build_parsers.sh`);
- **implementations**: independent decoders of the format for differential testing
  (`harness/differential/`), in C, C++, Go, Rust, Java, JavaScript and Python, and command-line
  tools;
- **readers**: 176 popular third-party readers of the eight formats, as Python packages,
  command-line programs, Go modules, Rust crates and npm packages. This version holds their recorded
  results only; the [artifact guide](../ARTIFACT.md#what-to-know) says why.

`harness/subjects.py` lists the benchmark:

| subject | declared classes | parser | implementations |
|---|---:|---|---:|
| png_large | 30 | libspng 0.7.4 | 11 |
| bmp_large | 64 | stb_image 2.30 | 12 |
| tga_large | 56 | stb_image 2.30 | 10 |
| wave_large | 60 | dr_wav 0.14.5 | 9 |
| tar_large | 39 | libarchive 3.8.7 | 8 |
| cbor_large | 32 | tinycbor 0.6.0 | 6 |
| json_large | 28 | cJSON 1.7.18 | 14 |
| xml_large | 76 | Expat 2.6.4 | 9 |

Two MUST rules remove declared classes: a hard link names an earlier member, so no member type
`hardlink` comes first in TAR, and a WAVE format other than PCM carries cbSize, so it has no
16-byte fmt chunk.

The agreement of the JSON, XML, PNG and WAVE implementations with public conformance suites is
in `data/differential/corpus/`, and the pinned sources and packages of every
implementation in `data/differential/MANIFEST.json`.
