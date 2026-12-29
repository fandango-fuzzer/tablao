/* libpng 1.6 (classic API): palette and low-depth grey expanded, grey to RGB, tRNS to alpha,
 * an opaque alpha channel added where the image has none, 16-bit samples kept (big-endian).
 * png_read_end checks the chunks after the image data. No gamma transform is requested. */
#include <png.h>
#include <setjmp.h>
#include "common.h"

struct source {
    const unsigned char *data;
    size_t length, offset;
};

static void read_cb(png_structp png, png_bytep out, png_size_t count) {
    struct source *source = png_get_io_ptr(png);
    if (source->offset + count > source->length) png_error(png, "read past end of data");
    memcpy(out, source->data + source->offset, count);
    source->offset += count;
}

static char message[256];

static void error_cb(png_structp png, png_const_charp text) {
    snprintf(message, sizeof message, "%s", text);
    png_longjmp(png, 1);
}

static void warning_cb(png_structp png, png_const_charp text) {
    (void)png;
    (void)text;
}

static void decode_one(int index, unsigned char *data, size_t length) {
    struct source source = {data, length, 0};
    png_structp png = png_create_read_struct(PNG_LIBPNG_VER_STRING, NULL, error_cb, warning_cb);
    png_infop info = png ? png_create_info_struct(png) : NULL;
    png_infop end = png ? png_create_info_struct(png) : NULL;
    unsigned char *volatile pixels = NULL;
    png_bytep *volatile rows = NULL;
    if (!png || !info || !end) {
        diff_reject(index, "png_create_read_struct");
        return;
    }
    message[0] = 0;
    if (setjmp(png_jmpbuf(png))) {
        diff_reject(index, message);
        free(pixels);
        free(rows);
        png_destroy_read_struct(&png, &info, &end);
        return;
    }
    png_set_read_fn(png, &source, read_cb);
    png_read_info(png, info);
    png_uint_32 width = png_get_image_width(png, info), height = png_get_image_height(png, info);
    int depth = png_get_bit_depth(png, info);
    png_set_expand(png);
    png_set_gray_to_rgb(png);
    int colour = png_get_color_type(png, info);
    if (!(colour & PNG_COLOR_MASK_ALPHA) && !png_get_valid(png, info, PNG_INFO_tRNS))
        png_set_add_alpha(png, depth == 16 ? 0xffff : 0xff, PNG_FILLER_AFTER);
    png_set_interlace_handling(png);
    png_read_update_info(png, info);
    size_t stride = png_get_rowbytes(png, info);
    if ((size_t)height * stride > ((size_t)1 << 28)) png_error(png, "image too large");
    pixels = malloc((size_t)height * stride + 1);
    rows = malloc(sizeof(png_bytep) * (height + 1));
    for (png_uint_32 y = 0; y < height; y++) rows[y] = pixels + (size_t)y * stride;
    png_read_image(png, rows);
    png_read_end(png, end);
    diff_image(index, width, height, 4, depth == 16 ? 16 : 8, pixels);
    free(pixels);
    free(rows);
    png_destroy_read_struct(&png, &info, &end);
}

DIFF_MAIN(decode_one)
