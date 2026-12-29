/* QCBOR 1.6.1: QCBORDecode_GetNext in map-as-array mode, so map keys of any type arrive as
 * items, with a memory pool for indefinite-length strings. The tree is rebuilt from the
 * nesting levels QCBOR reports. QCBOR turns some tagged items into its own types (dates,
 * bignums, decimal fractions, strings with a meaning such as URIs); the driver writes those
 * items from the bytes they were decoded from (QCBORDecode_Tell gives where an item starts
 * and ends), as the other libraries report them: a tag and its content. QCBOR's own checks of
 * such items stay its outcome, and QCBORDecode_Finish rejects trailing bytes. */
#include <qcbor/qcbor_decode.h>
#include "tree.h"

struct level {
    int map, count, tags;
};

static struct level stack[QCBOR_MAX_ARRAY_NESTING + 2];
static int depth;
static uint8_t pool[1 << 20];

/* Separator before a new element of the innermost open container. */
static void open_element(void) {
    if (!depth) return;
    struct level *top = &stack[depth - 1];
    if (top->map) tree_puts(top->count % 2 == 0 ? (top->count ? ",[" : "[") : ",");
    else if (top->count) tree_puts(",");
}

static void close_element(void) {
    if (!depth) return;
    struct level *top = &stack[depth - 1];
    top->count++;
    if (top->map && top->count % 2 == 0) tree_puts("]");
}

static void close_tags(int tags) {
    for (int i = 0; i < tags; i++) tree_puts("}");
}

static int scalar(const QCBORItem *item) {
    switch (item->uDataType) {
    case QCBOR_TYPE_INT64: tree_int(item->val.int64); return 1;
    case QCBOR_TYPE_UINT64: tree_uint(item->val.uint64); return 1;
#ifdef QCBOR_TYPE_65BIT_NEG_INT
    case QCBOR_TYPE_65BIT_NEG_INT: tree_negative(item->val.uint64); return 1;
#endif
    case QCBOR_TYPE_BYTE_STRING:
        tree_string("bytes", item->val.string.ptr, item->val.string.len);
        return 1;
    case QCBOR_TYPE_TEXT_STRING:
        tree_string("text", item->val.string.ptr, item->val.string.len);
        return 1;
    case QCBOR_TYPE_DOUBLE: tree_double(item->val.dfnum); return 1;
    case QCBOR_TYPE_FLOAT: tree_double(item->val.fnum); return 1;
    case QCBOR_TYPE_TRUE: tree_bool(1); return 1;
    case QCBOR_TYPE_FALSE: tree_bool(0); return 1;
    case QCBOR_TYPE_NULL: tree_null(); return 1;
    case QCBOR_TYPE_UNDEF: tree_undefined(); return 1;
    case QCBOR_TYPE_UKNOWN_SIMPLE: tree_simple(item->val.uSimple); return 1;
    }
    return 0;
}

/* The types QCBOR makes of tagged items. */
static int converted(uint8_t type) {
    switch (type) {
    case QCBOR_TYPE_POSBIGNUM: case QCBOR_TYPE_NEGBIGNUM: case QCBOR_TYPE_DATE_STRING:
    case QCBOR_TYPE_DATE_EPOCH: case QCBOR_TYPE_DECIMAL_FRACTION:
    case QCBOR_TYPE_DECIMAL_FRACTION_POS_BIGNUM: case QCBOR_TYPE_DECIMAL_FRACTION_NEG_BIGNUM:
    case QCBOR_TYPE_BIGFLOAT: case QCBOR_TYPE_BIGFLOAT_POS_BIGNUM:
    case QCBOR_TYPE_BIGFLOAT_NEG_BIGNUM: case QCBOR_TYPE_URI: case QCBOR_TYPE_BASE64URL:
    case QCBOR_TYPE_BASE64: case QCBOR_TYPE_REGEX: case QCBOR_TYPE_MIME:
    case QCBOR_TYPE_BINARY_MIME: case QCBOR_TYPE_UUID: case QCBOR_TYPE_DAYS_STRING:
    case QCBOR_TYPE_DAYS_EPOCH: case QBCOR_TYPE_WRAPPED_CBOR:
    case QBCOR_TYPE_WRAPPED_CBOR_SEQUENCE:
        return 1;
    }
    return 0;
}

/* The tree of the data item at p (n bytes left), written from its bytes; the bytes it takes,
 * or 0 if they are not one well-formed item (QCBOR decoded them, so they are). */
static size_t raw_item(const uint8_t *p, size_t n) {
    if (!n) return 0;
    uint8_t major = p[0] >> 5, info = p[0] & 31;
    uint64_t argument = info;
    size_t head = 1;
    if (info >= 24 && info <= 27) {
        size_t size = (size_t)1 << (info - 24);
        if (n < 1 + size) return 0;
        argument = 0;
        for (size_t i = 0; i < size; i++) argument = argument << 8 | p[1 + i];
        head += size;
    } else if (info > 27 && !(info == 31 && major >= 2 && major <= 5)) {
        return 0;
    }
    size_t used = head;
    switch (major) {
    case 0: tree_uint(argument); return head;
    case 1: tree_negative(argument); return head;
    case 2: case 3: {
        const char *kind = major == 2 ? "bytes" : "text";
        if (info != 31) {
            if (n - head < argument) return 0;
            tree_string(kind, p + head, (size_t)argument);
            return head + (size_t)argument;
        }
        uint8_t *joined = NULL;
        size_t length = 0;
        while (used < n && p[used] != 0xff) {  /* definite chunks of the same major type */
            uint8_t chunk_info = p[used] & 31;
            uint64_t size = chunk_info;
            size_t chunk_head = 1;
            if (chunk_info >= 24 && chunk_info <= 27) {
                size_t width = (size_t)1 << (chunk_info - 24);
                if (n - used < 1 + width) { free(joined); return 0; }
                size = 0;
                for (size_t i = 0; i < width; i++) size = size << 8 | p[used + 1 + i];
                chunk_head += width;
            }
            if (n - used - chunk_head < size) { free(joined); return 0; }
            joined = realloc(joined, length + (size_t)size + 1);
            memcpy(joined + length, p + used + chunk_head, (size_t)size);
            length += (size_t)size;
            used += chunk_head + (size_t)size;
        }
        if (used >= n) { free(joined); return 0; }
        tree_string(kind, joined, length);
        free(joined);
        return used + 1;
    }
    case 4: case 5: {
        tree_puts(major == 4 ? "{\"array\":[" : "{\"map\":[");
        for (uint64_t i = 0; info == 31 || i < argument; i++) {
            if (info == 31 && used < n && p[used] == 0xff) { used++; break; }
            if (major == 5) tree_puts(i ? ",[" : "[");
            else if (i) tree_puts(",");
            size_t taken = raw_item(p + used, n - used);
            if (!taken) return 0;
            used += taken;
            if (major == 5) {
                tree_puts(",");
                taken = raw_item(p + used, n - used);
                if (!taken) return 0;
                used += taken;
                tree_puts("]");
            }
        }
        tree_puts("]}");
        return used;
    }
    case 6: {
        tree_printf("{\"tag\":\"%" PRIu64 "\",\"item\":", argument);
        size_t taken = raw_item(p + head, n - head);
        if (!taken) return 0;
        tree_puts("}");
        return head + taken;
    }
    default:  /* 7: simple values and floats */
        if (info < 20) tree_simple(info);
        else if (info == 20 || info == 21) tree_bool(info == 21);
        else if (info == 22) tree_null();
        else if (info == 23) tree_undefined();
        else if (info == 24) tree_simple((unsigned)argument);
        else if (info == 25) tree_double(tree_half((uint16_t)argument));
        else if (info == 26) {
            uint32_t bits = (uint32_t)argument;
            float value;
            memcpy(&value, &bits, sizeof value);
            tree_double(value);
        } else if (info == 27) {
            double value;
            memcpy(&value, &argument, sizeof value);
            tree_double(value);
        } else return 0;
        return head;
    }
}

static void decode_one(int index, unsigned char *data, size_t length) {
    QCBORDecodeContext ctx;
    QCBORDecode_Init(&ctx, (UsefulBufC){data, length}, QCBOR_DECODE_MODE_MAP_AS_ARRAY);
    QCBORDecode_SetMemPool(&ctx, (UsefulBuf){pool, sizeof pool}, false);
    tree_reset();
    depth = 0;
    char message[96];
    for (int first = 1; first || depth; first = 0) {
        QCBORItem item;
        size_t start = QCBORDecode_Tell(&ctx);
        QCBORError error = QCBORDecode_GetNext(&ctx, &item);
        if (error) {
            diff_reject(index, qcbor_err_to_str(error));
            QCBORDecode_Finish(&ctx);
            return;
        }
        open_element();
        if (converted(item.uDataType)) {
            /* The break that ends an indefinite container may precede the item. */
            while (start < length && data[start] == 0xff) start++;
            size_t end = QCBORDecode_Tell(&ctx);
            if (end <= start || raw_item(data + start, end - start) != end - start) {
                diff_reject(index, "driver: QCBOR item not found in its bytes");
                QCBORDecode_Finish(&ctx);
                return;
            }
            close_element();
            goto finished;
        }
        int tags = 0;
        for (int i = QCBOR_MAX_TAGS_PER_ITEM - 1; i >= 0; i--) {
            uint64_t tag = QCBORDecode_GetNthTag(&ctx, &item, (uint32_t)i);
            if (tag == CBOR_TAG_INVALID64) continue;
            tree_printf("{\"tag\":\"%" PRIu64 "\",\"item\":", tag);
            tags++;
        }
        if (item.uDataType == QCBOR_TYPE_ARRAY || item.uDataType == QCBOR_TYPE_MAP_AS_ARRAY) {
            int map = item.uDataType == QCBOR_TYPE_MAP_AS_ARRAY;
            tree_puts(map ? "{\"map\":[" : "{\"array\":[");
            stack[depth++] = (struct level){map, 0, tags};
        } else if (scalar(&item)) {
            close_tags(tags);
            close_element();
        } else {
            snprintf(message, sizeof message, "driver: QCBOR item type %d not re-encoded",
                     item.uDataType);
            diff_reject(index, message);
            QCBORDecode_Finish(&ctx);
            return;
        }
    finished:
        /* Containers QCBOR reports as finished after this item. */
        while (depth > item.uNextNestLevel) {
            struct level done = stack[--depth];
            if (done.map && done.count % 2) {
                diff_reject(index, "map with a key and no value");
                QCBORDecode_Finish(&ctx);
                return;
            }
            tree_puts("]}");
            close_tags(done.tags);
            close_element();
        }
    }
    QCBORError error = QCBORDecode_Finish(&ctx);
    if (error) diff_reject(index, qcbor_err_to_str(error));
    else tree_emit(index);
}

DIFF_MAIN(decode_one)
