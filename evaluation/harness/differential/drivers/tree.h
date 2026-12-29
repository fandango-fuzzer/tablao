/* Typed value trees for the CBOR and TAR drivers, in the JSON the harness
 * reads:
 *
 *   {"int":"-17"}  {"bytes":"<hex>"}  {"text":"<hex of UTF-8>"}  {"array":[...]}
 *   {"map":[[key,value],...]}  {"tag":"<n>","item":v}  {"simple":n}  {"bool":true}
 *   {"null":true}  {"undefined":true}  {"float":"<16 hex digits of the IEEE double>"}
 *
 * Integers are decimal strings so 64-bit values and CBOR's 65-bit negatives survive JSON. A
 * float of any width is widened to double, which is exact.
 *
 * The value is collected in a buffer and printed only once the whole input decoded, so a
 * failure halfway gives a clean rejection line. */
#ifndef DIFF_TREE_H
#define DIFF_TREE_H

#include <inttypes.h>
#include <math.h>
#include <stdarg.h>
#include "common.h"

static char *tree_out;
static size_t tree_length, tree_capacity;

static void tree_reset(void) {
    tree_length = 0;
    if (!tree_out) {
        tree_capacity = 4096;
        tree_out = malloc(tree_capacity);
    }
    tree_out[0] = 0;
}

static void tree_put(const char *text, size_t length) {
    if (tree_length + length + 1 > tree_capacity) {
        tree_capacity = (tree_length + length + 1) * 2;
        tree_out = realloc(tree_out, tree_capacity);
    }
    memcpy(tree_out + tree_length, text, length);
    tree_length += length;
    tree_out[tree_length] = 0;
}

static void tree_puts(const char *text) { tree_put(text, strlen(text)); }

static void tree_printf(const char *format, ...) __attribute__((format(printf, 1, 2)));
static void tree_printf(const char *format, ...) {
    char buffer[256];
    va_list args;
    va_start(args, format);
    int length = vsnprintf(buffer, sizeof buffer, format, args);
    va_end(args);
    tree_put(buffer, (size_t)length);
}

static void tree_hex(const void *data, size_t length) {
    static const char digits[] = "0123456789abcdef";
    const unsigned char *bytes = data;
    for (size_t i = 0; i < length; i++) {
        char pair[2] = {digits[bytes[i] >> 4], digits[bytes[i] & 15]};
        tree_put(pair, 2);
    }
}

static void tree_emit(int index) {
    diff_begin(index);
    fputs(tree_out, stdout);
    diff_end();
}

static void tree_uint(uint64_t value) { tree_printf("{\"int\":\"%" PRIu64 "\"}", value); }

static void tree_int(int64_t value) { tree_printf("{\"int\":\"%" PRId64 "\"}", value); }

/* CBOR negative integer -1 - n, for any 64-bit n. */
static void tree_negative(uint64_t n) {
    if (n == UINT64_MAX) tree_puts("{\"int\":\"-18446744073709551616\"}");
    else tree_printf("{\"int\":\"-%" PRIu64 "\"}", n + 1);
}

static void tree_string(const char *kind, const void *data, size_t length) {
    tree_printf("{\"%s\":\"", kind);
    tree_hex(data, length);
    tree_puts("\"}");
}

static void tree_double(double value) {
    uint64_t bits;
    memcpy(&bits, &value, sizeof bits);
    tree_printf("{\"float\":\"%016" PRIx64 "\"}", bits);
}

static void tree_bool(int value) { tree_puts(value ? "{\"bool\":true}" : "{\"bool\":false}"); }

static void tree_null(void) { tree_puts("{\"null\":true}"); }

static void tree_undefined(void) { tree_puts("{\"undefined\":true}"); }

static void tree_simple(unsigned value) { tree_printf("{\"simple\":%u}", value); }

/* Half-precision bits to double (IEEE 754 binary16). */
static double tree_half(uint16_t half) {
    int exponent = (half >> 10) & 0x1f, mantissa = half & 0x3ff;
    double value;
    if (exponent == 0) value = ldexp(mantissa, -24);
    else if (exponent != 31) value = ldexp(mantissa + 1024, exponent - 25);
    else value = mantissa == 0 ? INFINITY : NAN;
    return half & 0x8000 ? -value : value;
}

#endif
