/* libspng 0.7.4 (csubjects/png): decodes to RGBA8, or RGBA16 for 16-bit images, with tRNS
 * applied, then reads the chunks after the image data up to IEND. */
#include "spng.h"
#include "common.h"

static void decode_one(int index, unsigned char *data, size_t length) {
    spng_ctx *ctx = spng_ctx_new(0);
    if (!ctx) { diff_reject(index, "spng_ctx_new"); return; }
    int error = spng_set_png_buffer(ctx, data, length);
    struct spng_ihdr ihdr;
    if (!error) error = spng_get_ihdr(ctx, &ihdr);
    if (error) { diff_reject(index, spng_strerror(error)); spng_ctx_free(ctx); return; }
    int format = ihdr.bit_depth == 16 ? SPNG_FMT_RGBA16 : SPNG_FMT_RGBA8;
    size_t size = 0;
    error = spng_decoded_image_size(ctx, format, &size);
    if (!error && (size == 0 || size > ((size_t)1 << 28))) {
        diff_reject(index, "image too large");
        spng_ctx_free(ctx);
        return;
    }
    unsigned char *out = error ? NULL : malloc(size);
    if (!error) error = spng_decode_image(ctx, out, size, format, SPNG_DECODE_TRNS);
    if (!error) error = spng_decode_chunks(ctx);
    if (error) diff_reject(index, spng_strerror(error));
    else if (format == SPNG_FMT_RGBA16) diff_image16(index, ihdr.width, ihdr.height, 4, (const uint16_t *)out);
    else diff_image(index, ihdr.width, ihdr.height, 4, 8, out);
    free(out);
    spng_ctx_free(ctx);
}

DIFF_MAIN(decode_one)
