/* Coverage harness for cJSON 1.7.18 (real C JSON parser), driven on JSON inputs.
 *
 * Reads each file on argv, parses it with cJSON_ParseWithLengthOpts over the file bytes plus one
 * appended NUL, with require_null_terminated set, and additionally requires the reported parse
 * end to be exactly the end of the file: trailing garbage or a truncated value is a failure. The
 * resulting tree is then walked, dispatching on the cJSON item type (object / array / string /
 * number / true / false / null), reading every key, string and number. Exits nonzero if ANY input
 * fails to read, parse, or walk. Build instrumented:
 *
 *   clang -fprofile-instr-generate -fcoverage-mapping -O0 -g cJSON.c harness.c -lm -o json_harness
 */
#include "cJSON.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/* Returns 1 if the subtree is well formed, 0 otherwise. */
static int walk(const cJSON *item, int depth) {
    if (item == NULL || depth > CJSON_NESTING_LIMIT) return 0;
    if (item->string != NULL) (void)strlen(item->string); /* object member key */
    if (cJSON_IsObject(item) || cJSON_IsArray(item)) {
        int n = cJSON_GetArraySize(item);
        int seen = 0;
        for (const cJSON *child = item->child; child != NULL; child = child->next) {
            if (cJSON_IsObject(item) && child->string == NULL) return 0;
            if (!walk(child, depth + 1)) return 0;
            seen++;
        }
        return seen == n;
    }
    if (cJSON_IsString(item)) return cJSON_GetStringValue(item) != NULL;
    if (cJSON_IsNumber(item)) { volatile double v = cJSON_GetNumberValue(item); (void)v; return 1; }
    if (cJSON_IsBool(item) || cJSON_IsNull(item)) return 1;
    return 0; /* cJSON_Invalid or an unexpected type */
}

static int decode(const char *path) {
    FILE *f = fopen(path, "rb");
    if (!f) return 0;
    if (fseek(f, 0, SEEK_END)) { fclose(f); return 0; }
    long n = ftell(f);
    if (n <= 0 || fseek(f, 0, SEEK_SET)) { fclose(f); return 0; }
    char *b = malloc((size_t)n + 1);
    if (!b) { fclose(f); return 0; }
    size_t g = fread(b, 1, (size_t)n, f);
    fclose(f);
    if (g != (size_t)n) { free(b); return 0; }
    b[n] = '\0';
    const char *end = NULL;
    cJSON *root = cJSON_ParseWithLengthOpts(b, (size_t)n + 1, &end, 1);
    int ok = root != NULL && end == b + n && walk(root, 0);
    cJSON_Delete(root);
    free(b);
    return ok;
}

int main(int argc, char **argv) {
    int failures = 0;
    for (int i = 1; i < argc; i++)
        if (!decode(argv[i])) failures++;
    return failures ? 1 : 0;
}
