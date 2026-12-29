/* libgd 2.3, its own TGA and BMP readers (gdImageCreateFromTgaPtr, gdImageCreateFromBmpPtr).
 * The first argument names the format. gd keeps 7-bit alpha (0 opaque, 127 transparent); it
 * is mapped to 8-bit alpha as 255 - round(a * 255 / 127). */
#include <gd.h>
#define DIFF_FIRST_FILE
#include "common.h"

static const char *format_name = "";

static int diff_first_file(int argc, char **argv) {
    if (argc > 1) format_name = argv[1];
    return 2;
}

static void decode_one(int index, unsigned char *data, size_t length) {
    gdImagePtr image = NULL;
    if (!strcmp(format_name, "tga")) image = gdImageCreateFromTgaPtr((int)length, data);
    else if (!strcmp(format_name, "bmp")) image = gdImageCreateFromBmpPtr((int)length, data);
    if (!image) {
        diff_reject(index, "gd could not read the image");
        return;
    }
    unsigned width = (unsigned)gdImageSX(image), height = (unsigned)gdImageSY(image);
    unsigned char *out = malloc((size_t)width * height * 4 + 1);
    int truecolour = gdImageTrueColor(image);
    for (unsigned y = 0; y < height; y++)
        for (unsigned x = 0; x < width; x++) {
            int colour = gdImageGetPixel(image, (int)x, (int)y);
            unsigned char *pixel = out + ((size_t)y * width + x) * 4;
            int alpha = truecolour ? gdTrueColorGetAlpha(colour) : gdImageAlpha(image, colour);
            pixel[0] = (unsigned char)(truecolour ? gdTrueColorGetRed(colour) : gdImageRed(image, colour));
            pixel[1] = (unsigned char)(truecolour ? gdTrueColorGetGreen(colour) : gdImageGreen(image, colour));
            pixel[2] = (unsigned char)(truecolour ? gdTrueColorGetBlue(colour) : gdImageBlue(image, colour));
            pixel[3] = (unsigned char)(255 - (alpha * 255 + 63) / 127);
        }
    diff_image(index, width, height, 4, 8, out);
    free(out);
    gdImageDestroy(image);
}

DIFF_MAIN(decode_one)
