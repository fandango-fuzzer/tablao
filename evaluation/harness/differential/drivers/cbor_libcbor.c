/* libcbor 0.14.0: cbor_load builds the item tree; trailing bytes after the item are rejected.
 * Indefinite-length strings are concatenated, as the value does not depend on chunking. */
#include <cbor.h>
#include "tree.h"

static int item(const cbor_item_t *it, int depth);

static void chunks(const cbor_item_t *it, int text) {
    size_t count = text ? cbor_string_chunk_count(it) : cbor_bytestring_chunk_count(it);
    cbor_item_t **parts = text ? cbor_string_chunks_handle(it) : cbor_bytestring_chunks_handle(it);
    tree_puts(text ? "{\"text\":\"" : "{\"bytes\":\"");
    for (size_t i = 0; i < count; i++)
        tree_hex(text ? cbor_string_handle(parts[i]) : cbor_bytestring_handle(parts[i]),
                 text ? cbor_string_length(parts[i]) : cbor_bytestring_length(parts[i]));
    tree_puts("\"}");
}

static int item(const cbor_item_t *it, int depth) {
    if (depth > 1000) return 0;
    switch (cbor_typeof(it)) {
    case CBOR_TYPE_UINT:
        tree_uint(cbor_get_int(it));
        return 1;
    case CBOR_TYPE_NEGINT:
        tree_negative(cbor_get_int(it));
        return 1;
    case CBOR_TYPE_BYTESTRING:
        if (cbor_bytestring_is_indefinite(it)) chunks(it, 0);
        else tree_string("bytes", cbor_bytestring_handle(it), cbor_bytestring_length(it));
        return 1;
    case CBOR_TYPE_STRING:
        if (cbor_string_is_indefinite(it)) chunks(it, 1);
        else tree_string("text", cbor_string_handle(it), cbor_string_length(it));
        return 1;
    case CBOR_TYPE_ARRAY: {
        size_t size = cbor_array_size(it);
        cbor_item_t **elements = cbor_array_handle(it);
        tree_puts("{\"array\":[");
        for (size_t i = 0; i < size; i++) {
            if (i) tree_puts(",");
            if (!item(elements[i], depth + 1)) return 0;
        }
        tree_puts("]}");
        return 1;
    }
    case CBOR_TYPE_MAP: {
        size_t size = cbor_map_size(it);
        struct cbor_pair *pairs = cbor_map_handle(it);
        tree_puts("{\"map\":[");
        for (size_t i = 0; i < size; i++) {
            tree_puts(i ? ",[" : "[");
            if (!item(pairs[i].key, depth + 1)) return 0;
            tree_puts(",");
            if (!item(pairs[i].value, depth + 1)) return 0;
            tree_puts("]");
        }
        tree_puts("]}");
        return 1;
    }
    case CBOR_TYPE_TAG: {
        cbor_item_t *tagged = cbor_tag_item(it);
        tree_printf("{\"tag\":\"%" PRIu64 "\",\"item\":", cbor_tag_value(it));
        int ok = item(tagged, depth + 1);
        cbor_decref(&tagged);
        tree_puts("}");
        return ok;
    }
    case CBOR_TYPE_FLOAT_CTRL:
        if (cbor_float_ctrl_is_ctrl(it)) {
            uint8_t value = cbor_ctrl_value(it);
            if (value == CBOR_CTRL_FALSE || value == CBOR_CTRL_TRUE) tree_bool(value == CBOR_CTRL_TRUE);
            else if (value == CBOR_CTRL_NULL) tree_null();
            else if (value == CBOR_CTRL_UNDEF) tree_undefined();
            else tree_simple(value);
        } else {
            tree_double(cbor_float_get_float(it));
        }
        return 1;
    }
    return 0;
}

static void decode_one(int index, unsigned char *data, size_t length) {
    struct cbor_load_result result;
    cbor_item_t *root = cbor_load(data, length, &result);
    tree_reset();
    if (!root || result.error.code != CBOR_ERR_NONE) {
        char message[64];
        snprintf(message, sizeof message, "cbor_load error %d at %zu", (int)result.error.code,
                 result.error.position);
        diff_reject(index, message);
    } else if (result.read != length) {
        diff_reject(index, "trailing bytes after the item");
    } else if (!item(root, 0)) {
        diff_reject(index, "unsupported item");
    } else {
        tree_emit(index);
    }
    if (root) cbor_decref(&root);
}

DIFF_MAIN(decode_one)
