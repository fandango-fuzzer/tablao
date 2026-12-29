/* yyjson 0.13.0 with default (RFC 8259) read flags plus YYJSON_READ_NUMBER_AS_RAW, so numbers
 * arrive as their lexemes. Strings may hold NUL bytes; their lengths are used. */
#include "yyjson.h"
#include "json.h"

static void value(yyjson_val *item) {
    switch (yyjson_get_type(item)) {
    case YYJSON_TYPE_NULL: jv_null(); return;
    case YYJSON_TYPE_BOOL: jv_bool(yyjson_get_bool(item)); return;
    case YYJSON_TYPE_RAW: jv_number_text(yyjson_get_raw(item), yyjson_get_len(item)); return;
    case YYJSON_TYPE_NUM: jv_double(yyjson_get_num(item)); return;
    case YYJSON_TYPE_STR: jv_string(yyjson_get_str(item), yyjson_get_len(item)); return;
    case YYJSON_TYPE_ARR: {
        tree_puts("{\"array\":[");
        size_t i, n;
        yyjson_val *child;
        yyjson_arr_foreach(item, i, n, child) {
            if (i) tree_puts(",");
            value(child);
        }
        tree_puts("]}");
        return;
    }
    case YYJSON_TYPE_OBJ: {
        tree_puts("{\"object\":[");
        size_t i, n;
        yyjson_val *key, *child;
        yyjson_obj_foreach(item, i, n, key, child) {
            jv_key(i == 0, yyjson_get_str(key), yyjson_get_len(key));
            value(child);
            tree_puts("]");
        }
        tree_puts("]}");
        return;
    }
    default:
        tree_puts("{\"unknown\":true}");
    }
}

static void decode_one(int index, unsigned char *data, size_t length) {
    yyjson_read_err error;
    yyjson_doc *doc = yyjson_read_opts((char *)data, length, YYJSON_READ_NUMBER_AS_RAW, NULL, &error);
    if (!doc) {
        diff_reject(index, error.msg);
        return;
    }
    tree_reset();
    value(yyjson_doc_get_root(doc));
    tree_emit(index);
    yyjson_doc_free(doc);
}

DIFF_MAIN(decode_one)
