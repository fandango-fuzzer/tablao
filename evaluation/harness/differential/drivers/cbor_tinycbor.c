/* tinycbor 0.6.0 (csubjects/cbor): one top-level item, walked with the CborValue API using
 * the parser's default checks. Trailing bytes after the item are rejected. */
#include "cbor.h"
#include "tree.h"

static CborError item(CborValue *it, int depth) {
    if (depth > 1000) return CborErrorNestingTooDeep;
    CborError error = CborNoError;
    switch (cbor_value_get_type(it)) {
    case CborIntegerType: {
        uint64_t raw;
        cbor_value_get_raw_integer(it, &raw);
        if (cbor_value_is_negative_integer(it)) tree_negative(raw);
        else tree_uint(raw);
        return cbor_value_advance_fixed(it);
    }
    case CborByteStringType:
    case CborTextStringType: {
        int text = cbor_value_is_text_string(it);
        size_t length = 0;
        error = cbor_value_calculate_string_length(it, &length);
        if (error) return error;
        uint8_t *data = malloc(length + 1);
        size_t copied = length + 1;
        if (text) error = cbor_value_copy_text_string(it, (char *)data, &copied, it);
        else error = cbor_value_copy_byte_string(it, data, &copied, it);
        if (!error) tree_string(text ? "text" : "bytes", data, copied);
        free(data);
        return error;
    }
    case CborArrayType:
    case CborMapType: {
        int map = cbor_value_is_map(it);
        CborValue inner;
        error = cbor_value_enter_container(it, &inner);
        if (error) return error;
        tree_puts(map ? "{\"map\":[" : "{\"array\":[");
        for (int count = 0; !cbor_value_at_end(&inner); count++) {
            if (count) tree_puts(",");
            if (map) tree_puts("[");
            error = item(&inner, depth + 1);
            if (error) return error;
            if (map) {
                if (cbor_value_at_end(&inner)) return CborErrorUnexpectedEOF;
                tree_puts(",");
                error = item(&inner, depth + 1);
                if (error) return error;
                tree_puts("]");
            }
        }
        tree_puts("]}");
        return cbor_value_leave_container(it, &inner);
    }
    case CborTagType: {
        CborTag tag;
        cbor_value_get_tag(it, &tag);
        error = cbor_value_advance_fixed(it);
        if (error) return error;
        if (cbor_value_at_end(it)) return CborErrorUnexpectedEOF;
        tree_printf("{\"tag\":\"%" PRIu64 "\",\"item\":", (uint64_t)tag);
        error = item(it, depth + 1);
        tree_puts("}");
        return error;
    }
    case CborSimpleType: {
        uint8_t simple;
        cbor_value_get_simple_type(it, &simple);
        tree_simple(simple);
        return cbor_value_advance_fixed(it);
    }
    case CborBooleanType: {
        bool value;
        cbor_value_get_boolean(it, &value);
        tree_bool(value);
        return cbor_value_advance_fixed(it);
    }
    case CborNullType:
        tree_null();
        return cbor_value_advance_fixed(it);
    case CborUndefinedType:
        tree_undefined();
        return cbor_value_advance_fixed(it);
    case CborHalfFloatType: {
        uint16_t half;
        cbor_value_get_half_float(it, &half);
        tree_double(tree_half(half));
        return cbor_value_advance_fixed(it);
    }
    case CborFloatType: {
        float value;
        cbor_value_get_float(it, &value);
        tree_double(value);
        return cbor_value_advance_fixed(it);
    }
    case CborDoubleType: {
        double value;
        cbor_value_get_double(it, &value);
        tree_double(value);
        return cbor_value_advance_fixed(it);
    }
    default:
        return CborErrorUnknownType;
    }
}

static void decode_one(int index, unsigned char *data, size_t length) {
    CborParser parser;
    CborValue it;
    tree_reset();
    CborError error = cbor_parser_init(data, length, 0, &parser, &it);
    if (!error && cbor_value_at_end(&it)) error = CborErrorUnexpectedEOF;
    if (!error) error = item(&it, 0);
    if (!error && cbor_value_get_next_byte(&it) != data + length) error = CborErrorGarbageAtEnd;
    if (error) diff_reject(index, cbor_error_string(error));
    else tree_emit(index);
}

DIFF_MAIN(decode_one)
