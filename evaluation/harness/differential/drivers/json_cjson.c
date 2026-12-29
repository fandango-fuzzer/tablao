/* cJSON 1.7.18 (csubjects/json): cJSON_ParseWithLengthOpts on the whole input, trailing
 * bytes other than whitespace rejected. cJSON keeps every number as a double and strings as
 * NUL-terminated C strings, so a \u0000 escape ends the string early. */
#include "cJSON.h"
#include "json.h"

static void value(const cJSON *item) {
    if (cJSON_IsNull(item)) jv_null();
    else if (cJSON_IsBool(item)) jv_bool(cJSON_IsTrue(item));
    else if (cJSON_IsNumber(item)) jv_double(item->valuedouble);
    else if (cJSON_IsString(item)) jv_string(item->valuestring, strlen(item->valuestring));
    else if (cJSON_IsArray(item)) {
        tree_puts("{\"array\":[");
        for (const cJSON *child = item->child; child; child = child->next) {
            if (child != item->child) tree_puts(",");
            value(child);
        }
        tree_puts("]}");
    } else if (cJSON_IsObject(item)) {
        tree_puts("{\"object\":[");
        for (const cJSON *child = item->child; child; child = child->next) {
            jv_key(child == item->child, child->string, strlen(child->string));
            value(child);
            tree_puts("]");
        }
        tree_puts("]}");
    } else {
        tree_puts("{\"unknown\":true}");
    }
}

static void decode_one(int index, unsigned char *data, size_t length) {
    const char *end = NULL;
    cJSON *root = cJSON_ParseWithLengthOpts((const char *)data, length, &end, 0);
    if (!root) {
        diff_reject(index, "cJSON_Parse failed");
        return;
    }
    while (end && end < (const char *)data + length && (*end == ' ' || *end == '\t' ||
                                                       *end == '\n' || *end == '\r'))
        end++;
    tree_reset();
    if (end != (const char *)data + length) diff_reject(index, "bytes after the value");
    else {
        value(root);
        tree_emit(index);
    }
    cJSON_Delete(root);
}

DIFF_MAIN(decode_one)
