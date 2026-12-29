/* json-c (system package), json_tokener_parse_ex with the default (non-strict) flags that
 * json_tokener_parse uses; the whole input must be consumed. json-c objects are hash tables
 * that keep the last value of a duplicated key. In this mode an integer literal outside
 * int64 (negative) or uint64 (positive) is saturated to the nearest bound, which is json-c's
 * own reading and is reported as it is. */
#include <json-c/json.h>
#include "json.h"

static void value(struct json_object *item) {
    switch (json_object_get_type(item)) {
    case json_type_null: jv_null(); return;
    case json_type_boolean: jv_bool(json_object_get_boolean(item)); return;
    case json_type_int: {
        /* json-c holds an integer as int64 or, above INT64_MAX, as uint64; get_int64
         * saturates the latter, so it is read again as uint64. */
        int64_t value = json_object_get_int64(item);
        if (value == INT64_MAX)
            tree_printf("{\"number\":\"%llu\"}", (unsigned long long)json_object_get_uint64(item));
        else
            tree_printf("{\"number\":\"%lld\"}", (long long)value);
        return;
    }
    case json_type_double: jv_double(json_object_get_double(item)); return;
    case json_type_string:
        jv_string(json_object_get_string(item), (size_t)json_object_get_string_len(item));
        return;
    case json_type_array: {
        tree_puts("{\"array\":[");
        size_t n = json_object_array_length(item);
        for (size_t i = 0; i < n; i++) {
            if (i) tree_puts(",");
            value(json_object_array_get_idx(item, i));
        }
        tree_puts("]}");
        return;
    }
    case json_type_object: {
        tree_puts("{\"object\":[");
        int first = 1;
        json_object_object_foreach(item, key, child) {
            jv_key(first, key, strlen(key));
            first = 0;
            if (child) value(child);
            else jv_null();
            tree_puts("]");
        }
        tree_puts("]}");
        return;
    }
    }
}

/* The input is passed with its terminating NUL, as json_tokener_parse does: without it the
 * tokener cannot know that a top-level number or literal has ended and asks for more. */
static void decode_one(int index, unsigned char *data, size_t length) {
    char *text = malloc(length + 1);
    memcpy(text, data, length);
    text[length] = 0;
    struct json_tokener *tokener = json_tokener_new();
    struct json_object *root = json_tokener_parse_ex(tokener, text, (int)length + 1);
    enum json_tokener_error error = json_tokener_get_error(tokener);
    size_t used = json_tokener_get_parse_end(tokener);
    free(text);
    if (error != json_tokener_success) {
        diff_reject(index, json_tokener_error_desc(error));
    } else if (used != length && used != length + 1) {
        diff_reject(index, "bytes after the value");
    } else {
        tree_reset();
        if (root) value(root);
        else jv_null();
        tree_emit(index);
    }
    if (root) json_object_put(root);
    json_tokener_free(tokener);
}

DIFF_MAIN(decode_one)
