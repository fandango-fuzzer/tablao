/* Coverage harness for tinycbor (real C CBOR parser), driven on CBOR inputs.
 *
 * Reads each file on argv, inits the parser, and recursively walks the data item — dispatching on
 * the CBOR MAJOR TYPE (int / byte string / text string / array / map / tag / simple-float). That
 * dispatch is where the major-type "islands" map to disjoint tinycbor code. Malformed input fails
 * init or advance; we continue. Build instrumented:
 *
 *   clang -fprofile-instr-generate -fcoverage-mapping -O0 -g cborparser.c cborerrorstrings.c \
 *         harness.c -o cbor_harness
 */
#include "cbor.h"
#include <stdio.h>
#include <stdlib.h>

/* Returns CborNoError only if the whole (sub)item was consumed cleanly. On any error (e.g. a
 * truncated/malformed container) we PROPAGATE it and do NOT call cbor_value_leave_container — the
 * tinycbor API contract requires a container be consumed to its end before leaving, so leaving a
 * partially-consumed one is misuse (it trips a debug assert). This keeps the harness correct on
 * malformed input rather than aborting. */
static CborError walk(CborValue *it) {
    while (!cbor_value_at_end(it)) {
        CborType t = cbor_value_get_type(it);
        if (t == CborArrayType || t == CborMapType) {
            CborValue rec;
            CborError e = cbor_value_enter_container(it, &rec);
            if (e != CborNoError) return e;
            e = walk(&rec);
            if (e != CborNoError) return e;               /* don't leave a partial container */
            e = cbor_value_leave_container(it, &rec);
            if (e != CborNoError) return e;
            continue;
        }
        if (t == CborIntegerType) {
            int64_t v;
            cbor_value_get_int64(it, &v);
        } else if (t == CborByteStringType || t == CborTextStringType) {
            size_t n;
            cbor_value_calculate_string_length(it, &n);
        } else if (t == CborTagType) {
            CborTag tag;
            cbor_value_get_tag(it, &tag);
        }
        CborError e = cbor_value_advance(it);
        if (e != CborNoError) return e;
    }
    return CborNoError;
}

int main(int argc, char **argv) {
    for (int i = 1; i < argc; i++) {
        FILE *f = fopen(argv[i], "rb");
        if (!f) continue;
        fseek(f, 0, SEEK_END);
        long n = ftell(f);
        fseek(f, 0, SEEK_SET);
        if (n > 0) {
            uint8_t *b = malloc((size_t)n);
            if (b) {
                size_t g = fread(b, 1, (size_t)n, f);
                CborParser parser;
                CborValue value;
                if (cbor_parser_init(b, g, 0, &parser, &value) == CborNoError)
                    walk(&value);
                free(b);
            }
        }
        fclose(f);
    }
    return 0;
}
