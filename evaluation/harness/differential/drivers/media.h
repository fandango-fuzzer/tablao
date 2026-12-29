/* Value shape of the WAVE drivers (harness/differential/wave.py):
 *
 *   {"channels":C,"rate":R,"bits":B,"format":"pcm"|"float"|...,"frames":N,
 *    "s32":"<hex, little-endian int32 per sample, left-justified>"}
 * or "f64" (little-endian doubles) for floating-point data.
 */
#ifndef DIFF_MEDIA_H
#define DIFF_MEDIA_H

#include "common.h"

static void media_text(const char *text) {
    /* A JSON string without quotes, backslashes or control characters. */
    for (const char *c = text ? text : ""; *c; c++) {
        unsigned char ch = (unsigned char)*c;
        putchar(ch < 32 || ch == '"' || ch == '\\' || ch > 126 ? '?' : ch);
    }
}

/* One WAVE value with int32 samples, left-justified (a 16-bit sample s is s << 16). */
static void media_wave_s32(int index, unsigned channels, unsigned long rate, unsigned bits,
                           const char *format, unsigned long long frames,
                           const int32_t *samples) {
    diff_begin(index);
    printf("{\"channels\":%u,\"rate\":%lu,\"bits\":%u,\"format\":\"", channels, rate, bits);
    media_text(format);
    printf("\",\"frames\":%llu,\"s32\":\"", frames);
    unsigned long long count = frames * channels;
    for (unsigned long long i = 0; i < count; i++) {
        uint32_t v = (uint32_t)samples[i];
        unsigned char bytes[4] = {(unsigned char)v, (unsigned char)(v >> 8),
                                  (unsigned char)(v >> 16), (unsigned char)(v >> 24)};
        diff_hex(bytes, 4);
    }
    printf("\"}");
    diff_end();
}

/* The same with int64 samples, left-justified (integer data wider than 32 bits). */
static void media_wave_s64(int index, unsigned channels, unsigned long rate, unsigned bits,
                           const char *format, unsigned long long frames,
                           const int64_t *samples) {
    diff_begin(index);
    printf("{\"channels\":%u,\"rate\":%lu,\"bits\":%u,\"format\":\"", channels, rate, bits);
    media_text(format);
    printf("\",\"frames\":%llu,\"s64\":\"", frames);
    unsigned long long count = frames * channels;
    for (unsigned long long i = 0; i < count; i++) {
        uint64_t v = (uint64_t)samples[i];
        unsigned char bytes[8];
        for (int b = 0; b < 8; b++) bytes[b] = (unsigned char)(v >> (8 * b));
        diff_hex(bytes, 8);
    }
    printf("\"}");
    diff_end();
}

/* The same with double samples (floating-point data). */
static void media_wave_f64(int index, unsigned channels, unsigned long rate, unsigned bits,
                           const char *format, unsigned long long frames,
                           const double *samples) {
    diff_begin(index);
    printf("{\"channels\":%u,\"rate\":%lu,\"bits\":%u,\"format\":\"", channels, rate, bits);
    media_text(format);
    printf("\",\"frames\":%llu,\"f64\":\"", frames);
    unsigned long long count = frames * channels;
    for (unsigned long long i = 0; i < count; i++) {
        uint64_t v;
        memcpy(&v, &samples[i], 8);
        unsigned char bytes[8];
        for (int b = 0; b < 8; b++) bytes[b] = (unsigned char)(v >> (8 * b));
        diff_hex(bytes, 8);
    }
    printf("\"}");
    diff_end();
}

#endif
