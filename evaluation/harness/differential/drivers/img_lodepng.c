/* LodePNG: decodes to RGBA at 8 bits, or at 16 bits (big-endian) for 16-bit images. CRCs and
 * the zlib checksum are checked (the library defaults). */
#include "lodepng.h"
#include "common.h"

static void decode_one(int index, unsigned char *data, size_t length) {
    LodePNGState state;
    lodepng_state_init(&state);
    unsigned width = 0, height = 0;
    unsigned error = lodepng_inspect(&width, &height, &state, data, length);
    if (error) {
        diff_reject(index, lodepng_error_text(error));
        lodepng_state_cleanup(&state);
        return;
    }
    unsigned bits = state.info_png.color.bitdepth == 16 ? 16 : 8;
    state.info_raw.colortype = LCT_RGBA;
    state.info_raw.bitdepth = bits;
    unsigned char *out = NULL;
    error = lodepng_decode(&out, &width, &height, &state, data, length);
    if (error) diff_reject(index, lodepng_error_text(error));
    else diff_image(index, width, height, 4, (int)bits, out);
    free(out);
    lodepng_state_cleanup(&state);
}

DIFF_MAIN(decode_one)
