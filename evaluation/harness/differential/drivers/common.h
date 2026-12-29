/* Shared helpers of the C drivers of the differential harness (harness/differential/core.py).
 *
 * A driver decodes every file named on its command line and prints one line per file, in
 * order: "<index>\tok\t<json>" or "<index>\treject\t<message>". Lines are flushed at once, so
 * the harness knows which input was running when a sanitizer or a signal stopped the process.
 * Strings in the JSON are printed as hex, so no escaping is needed.
 */
#ifndef DIFF_COMMON_H
#define DIFF_COMMON_H

#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "crash.h"

static unsigned char *diff_read_file(const char *path, size_t *length) {
    FILE *file = fopen(path, "rb");
    if (!file) return NULL;
    size_t capacity = 4096, size = 0;
    unsigned char *data = malloc(capacity);
    for (;;) {
        if (size == capacity) {
            capacity *= 2;
            data = realloc(data, capacity);
        }
        size_t got = fread(data + size, 1, capacity - size, file);
        if (got == 0) break;
        size += got;
    }
    fclose(file);
    *length = size;
    return data;
}

static void diff_reject(int index, const char *message) {
    printf("%d\treject\t", index);
    for (const char *c = message ? message : "error"; *c; c++)
        putchar(*c == '\t' || *c == '\n' ? ' ' : *c);
    putchar('\n');
    fflush(stdout);
}

static void diff_begin(int index) { printf("%d\tok\t", index); }

static void diff_end(void) {
    putchar('\n');
    fflush(stdout);
}

static void diff_hex(const unsigned char *data, size_t length) {
    static const char digits[] = "0123456789abcdef";
    for (size_t i = 0; i < length; i++) {
        putchar(digits[data[i] >> 4]);
        putchar(digits[data[i] & 15]);
    }
}

/* An image as the harness expects it: rows top-down, `channels` samples per pixel (1 grey,
 * 2 grey+alpha, 3 RGB, 4 RGBA), 8-bit samples or 16-bit samples in big-endian order. */
static void diff_image(int index, unsigned width, unsigned height, int channels, int bits,
                       const unsigned char *samples) {
    diff_begin(index);
    printf("{\"w\":%u,\"h\":%u,\"c\":%d,\"bits\":%d,\"data\":\"", width, height, channels, bits);
    diff_hex(samples, (size_t)width * height * channels * (bits / 8));
    printf("\"}");
    diff_end();
}

/* The same for 16-bit samples held in host order. */
static void diff_image16(int index, unsigned width, unsigned height, int channels,
                         const uint16_t *samples) {
    size_t count = (size_t)width * height * channels;
    unsigned char *bytes = malloc(count * 2 + 1);
    for (size_t i = 0; i < count; i++) {
        bytes[2 * i] = (unsigned char)(samples[i] >> 8);
        bytes[2 * i + 1] = (unsigned char)(samples[i] & 0xff);
    }
    diff_image(index, width, height, channels, 16, bytes);
    free(bytes);
}

#define DIFF_MAIN(decode_one)                                              \
    int main(int argc, char **argv) {                                      \
        diff_install_crash_handlers();                                     \
        int first = diff_first_file(argc, argv);                           \
        for (int i = first; i < argc; i++) {                               \
            size_t length = 0;                                             \
            unsigned char *data = diff_read_file(argv[i], &length);        \
            if (!data) {                                                   \
                diff_reject(i - first, "cannot read file");                \
                continue;                                                  \
            }                                                              \
            decode_one(i - first, data, length);                           \
            free(data);                                                    \
        }                                                                  \
        return 0;                                                          \
    }

#ifndef DIFF_FIRST_FILE
static int diff_first_file(int argc, char **argv) {
    (void)argc;
    (void)argv;
    return 1;
}
#endif

#endif
