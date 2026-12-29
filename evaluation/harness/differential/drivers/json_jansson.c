/* jansson 2.15.1 (built here with ASan and UBSan): json_loadb with JSON_DECODE_ANY (RFC 8259
 * allows any value at the top level) and JSON_ALLOW_NUL (a \u0000 escape is valid JSON), the
 * library's defaults otherwise. jansson keeps integers as json_int_t (long long) and rejects
 * an integer literal outside its range ("too big integer"); reals are doubles. Duplicate
 * member names keep the last value. Value shape of drivers/json.h. */
#include <jansson.h>

#include "json.h"

static void value(json_t *item) {
    switch (json_typeof(item)) {
    case JSON_NULL: jv_null(); return;
    case JSON_TRUE: jv_bool(1); return;
    case JSON_FALSE: jv_bool(0); return;
    case JSON_INTEGER:
        tree_printf("{\"number\":\"%" JSON_INTEGER_FORMAT "\"}", json_integer_value(item));
        return;
    case JSON_REAL: jv_double(json_real_value(item)); return;
    case JSON_STRING: jv_string(json_string_value(item), json_string_length(item)); return;
    case JSON_ARRAY: {
        tree_puts("{\"array\":[");
        for (size_t i = 0; i < json_array_size(item); i++) {
            if (i) tree_puts(",");
            value(json_array_get(item, i));
        }
        tree_puts("]}");
        return;
    }
    case JSON_OBJECT: {
        tree_puts("{\"object\":[");
        int first = 1;
        for (void *it = json_object_iter(item); it; it = json_object_iter_next(item, it)) {
            jv_key(first, json_object_iter_key(it), json_object_iter_key_len(it));
            first = 0;
            value(json_object_iter_value(it));
            tree_puts("]");
        }
        tree_puts("]}");
        return;
    }
    }
    tree_puts("{\"unknown\":true}");
}

static void decode_one(int index, unsigned char *data, size_t length) {
    json_error_t error;
    json_t *root = json_loadb((const char *)data, length, JSON_DECODE_ANY | JSON_ALLOW_NUL,
                              &error);
    if (!root) {
        diff_reject(index, error.text);
        return;
    }
    tree_reset();
    value(root);
    tree_emit(index);
    json_decref(root);
}

DIFF_MAIN(decode_one)
