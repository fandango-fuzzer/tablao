/* stb_image (csubjects/tga/stb_image.h, v2.30): PNG, BMP and TGA.
 * 16-bit files are decoded with the 16-bit API, everything else at 8 bits, in the file's own
 * channel count. */
#define STB_IMAGE_IMPLEMENTATION
#define STBI_NO_STDIO
#include "stb_image.h"
#include "common.h"

static void decode_one(int index, unsigned char *data, size_t length) {
    int width, height, channels;
    if (stbi_is_16_bit_from_memory(data, (int)length)) {
        stbi_us *image = stbi_load_16_from_memory(data, (int)length, &width, &height, &channels, 0);
        if (!image) { diff_reject(index, stbi_failure_reason()); return; }
        diff_image16(index, (unsigned)width, (unsigned)height, channels, image);
        stbi_image_free(image);
        return;
    }
    stbi_uc *image = stbi_load_from_memory(data, (int)length, &width, &height, &channels, 0);
    if (!image) { diff_reject(index, stbi_failure_reason()); return; }
    diff_image(index, (unsigned)width, (unsigned)height, channels, 8, image);
    stbi_image_free(image);
}

DIFF_MAIN(decode_one)
