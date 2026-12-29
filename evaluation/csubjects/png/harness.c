/* Coverage harness for libspng (real C PNG decoder).
 *
 * Reads each PNG file named on argv, runs the FULL decode to RGBA8 so the colour-type-specific
 * code paths execute (palette indexing / truecolor / grayscale / alpha) — that is where the
 * PNG colour-type "islands" map to disjoint decoder code. Malformed inputs are handled
 * gracefully (libspng returns an error; we continue). Compile instrumented:
 *
 *   clang -fprofile-instr-generate -fcoverage-mapping -O0 -g spng.c harness.c -lz -o png_harness
 *
 * Run a suite (coverage accumulates into the profraw):
 *   LLVM_PROFILE_FILE=cov.profraw ./png_harness suite/*.png
 */
#include <stdio.h>
#include <stdlib.h>
#include "spng.h"

static void decode_one(const unsigned char *buf, size_t len) {
    spng_ctx *ctx = spng_ctx_new(0);
    if (!ctx) return;
    if (spng_set_png_buffer(ctx, buf, len)) { spng_ctx_free(ctx); return; }
    struct spng_ihdr ihdr;
    if (spng_get_ihdr(ctx, &ihdr)) { spng_ctx_free(ctx); return; }
    size_t out_size = 0;
    if (spng_decoded_image_size(ctx, SPNG_FMT_RGBA8, &out_size) ||
        out_size == 0 || out_size > (1u << 26)) { spng_ctx_free(ctx); return; }
    void *out = malloc(out_size);
    if (out) {
        spng_decode_image(ctx, out, out_size, SPNG_FMT_RGBA8, 0);
        free(out);
    }
    spng_ctx_free(ctx);
}

int main(int argc, char **argv) {
    for (int i = 1; i < argc; i++) {
        FILE *f = fopen(argv[i], "rb");
        if (!f) continue;
        fseek(f, 0, SEEK_END);
        long n = ftell(f);
        fseek(f, 0, SEEK_SET);
        if (n > 0) {
            unsigned char *buf = malloc((size_t)n);
            if (buf) {
                size_t got = fread(buf, 1, (size_t)n, f);
                decode_one(buf, got);
                free(buf);
            }
        }
        fclose(f);
    }
    return 0;
}
