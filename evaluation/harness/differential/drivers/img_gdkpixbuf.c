/* gdk-pixbuf (system package) loaders, fed through GdkPixbufLoader with an explicit type (the
 * first argument: bmp, tga, png). The BMP and TGA loaders are gdk-pixbuf's own code; PNG goes
 * through libpng. Pixels are 8-bit RGB or RGBA. */
#include <gdk-pixbuf/gdk-pixbuf.h>
#define DIFF_FIRST_FILE
#include "common.h"

static const char *format_name = "";

static int diff_first_file(int argc, char **argv) {
    if (argc > 1) format_name = argv[1];
    return 2;
}

static void decode_one(int index, unsigned char *data, size_t length) {
    GError *error = NULL;
    GdkPixbufLoader *loader = gdk_pixbuf_loader_new_with_type(format_name, &error);
    if (!loader) {
        diff_reject(index, error ? error->message : "no loader");
        g_clear_error(&error);
        return;
    }
    gboolean ok = gdk_pixbuf_loader_write(loader, data, length, &error);
    if (ok) ok = gdk_pixbuf_loader_close(loader, &error);
    else gdk_pixbuf_loader_close(loader, NULL);
    GdkPixbuf *pixbuf = ok ? gdk_pixbuf_loader_get_pixbuf(loader) : NULL;
    if (!pixbuf) {
        diff_reject(index, error ? error->message : "no image");
        g_clear_error(&error);
        g_object_unref(loader);
        return;
    }
    int width = gdk_pixbuf_get_width(pixbuf), height = gdk_pixbuf_get_height(pixbuf);
    int channels = gdk_pixbuf_get_n_channels(pixbuf), stride = gdk_pixbuf_get_rowstride(pixbuf);
    if (gdk_pixbuf_get_bits_per_sample(pixbuf) != 8 || (channels != 3 && channels != 4)) {
        diff_reject(index, "unexpected pixbuf layout");
        g_object_unref(loader);
        return;
    }
    const guchar *pixels = gdk_pixbuf_read_pixels(pixbuf);
    unsigned char *out = malloc((size_t)width * height * channels + 1);
    for (int y = 0; y < height; y++)
        memcpy(out + (size_t)y * width * channels, pixels + (size_t)y * stride,
               (size_t)width * channels);
    diff_image(index, (unsigned)width, (unsigned)height, channels, 8, out);
    free(out);
    g_object_unref(loader);
}

DIFF_MAIN(decode_one)
