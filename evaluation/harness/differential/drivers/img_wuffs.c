/* Wuffs v0.4 image decoders (PNG, BMP, TGA) through the low-level C API. The
 * first argument names the format; the others are files. Images are decoded to
 * non-premultiplied RGBA, at 16 bits per sample when the source has more than 32 bits per
 * pixel and the decoder can convert to that; otherwise at 8 bits. */
#define WUFFS_IMPLEMENTATION
#include "wuffs-v0.4.c"
#define DIFF_FIRST_FILE
#include "common.h"

static const char *format_name = "";

static int diff_first_file(int argc, char **argv) {
    if (argc > 1) format_name = argv[1];
    return 2;
}

static wuffs_base__image_decoder *make_decoder(void) {
    if (!strcmp(format_name, "png")) return wuffs_png__decoder__alloc_as__wuffs_base__image_decoder();
    if (!strcmp(format_name, "bmp")) return wuffs_bmp__decoder__alloc_as__wuffs_base__image_decoder();
    if (!strcmp(format_name, "tga")) return wuffs_targa__decoder__alloc_as__wuffs_base__image_decoder();
    return NULL;
}

/* Returns 1 when a line was printed for this input. With `quiet`, a failed frame decode
 * prints nothing, so the caller can retry at 8 bits. */
static int decode(int index, unsigned char *data, size_t length, uint32_t pixfmt, int quiet) {
    wuffs_base__image_decoder *decoder = make_decoder();
    if (!decoder) {
        diff_reject(index, "unknown format");
        return 1;
    }
    wuffs_base__io_buffer source = wuffs_base__ptr_u8__reader(data, length, true);
    wuffs_base__image_config config;
    wuffs_base__status status =
        wuffs_base__image_decoder__decode_image_config(decoder, &config, &source);
    if (!wuffs_base__status__is_ok(&status)) {
        diff_reject(index, wuffs_base__status__message(&status));
        free(decoder);
        return 1;
    }
    uint32_t width = wuffs_base__pixel_config__width(&config.pixcfg);
    uint32_t height = wuffs_base__pixel_config__height(&config.pixcfg);
    wuffs_base__pixel_format source_format = wuffs_base__pixel_config__pixel_format(&config.pixcfg);
    uint32_t source_bits = wuffs_base__pixel_format__bits_per_pixel(&source_format);
    if (pixfmt == 0)
        pixfmt = source_bits > 32 ? WUFFS_BASE__PIXEL_FORMAT__RGBA_NONPREMUL_4X16LE
                                  : WUFFS_BASE__PIXEL_FORMAT__RGBA_NONPREMUL;
    int bytes = pixfmt == WUFFS_BASE__PIXEL_FORMAT__RGBA_NONPREMUL_4X16LE ? 8 : 4;
    if ((uint64_t)width * height * bytes > ((uint64_t)1 << 28)) {
        diff_reject(index, "image too large");
        free(decoder);
        return 1;
    }
    wuffs_base__pixel_config__set(&config.pixcfg, pixfmt, WUFFS_BASE__PIXEL_SUBSAMPLING__NONE,
                                  width, height);
    size_t size = (size_t)width * height * bytes;
    uint8_t *pixels = calloc(size + 1, 1);
    wuffs_base__pixel_buffer buffer;
    status = wuffs_base__pixel_buffer__set_from_slice(&buffer, &config.pixcfg,
                                                      wuffs_base__make_slice_u8(pixels, size));
    uint64_t work_length = wuffs_base__image_decoder__workbuf_len(decoder).max_incl;
    uint8_t *work = malloc(work_length + 1);
    if (wuffs_base__status__is_ok(&status))
        status = wuffs_base__image_decoder__decode_frame(
            decoder, &buffer, &source, WUFFS_BASE__PIXEL_BLEND__SRC,
            wuffs_base__make_slice_u8(work, work_length), NULL);
    int printed = 1;
    if (!wuffs_base__status__is_ok(&status)) {
        if (quiet) printed = 0;
        else diff_reject(index, wuffs_base__status__message(&status));
    } else if (bytes == 8) {
        size_t count = (size_t)width * height * 4;
        uint16_t *samples = malloc(count * sizeof(uint16_t) + 1);
        for (size_t i = 0; i < count; i++)
            samples[i] = (uint16_t)(pixels[2 * i] | (pixels[2 * i + 1] << 8));
        diff_image16(index, width, height, 4, samples);
        free(samples);
    } else {
        diff_image(index, width, height, 4, 8, pixels);
    }
    free(work);
    free(pixels);
    free(decoder);
    return printed;
}

static void decode_one(int index, unsigned char *data, size_t length) {
    if (!decode(index, data, length, 0, 1))
        decode(index, data, length, WUFFS_BASE__PIXEL_FORMAT__RGBA_NONPREMUL, 0);
}

DIFF_MAIN(decode_one)
