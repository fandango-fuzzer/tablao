/* JSON values as the harness reads them (built on the buffer of tree.h):
 *
 *   {"null":true}  {"bool":true}  {"number":"<text>"}  {"string":"<hex of UTF-8>"}
 *   {"array":[...]}  {"object":[["<hex key>",value],...]}
 *
 * `number` is the lexeme where the library keeps it, otherwise the library's value printed
 * exactly (%.17g for a double, decimal for an integer). Object members keep the library's
 * order and duplicates; the harness reduces them to JSON's last-member-wins reading. */
#ifndef DIFF_JSON_H
#define DIFF_JSON_H

#include "tree.h"

static void jv_null(void) { tree_puts("{\"null\":true}"); }

static void jv_bool(int value) { tree_puts(value ? "{\"bool\":true}" : "{\"bool\":false}"); }

static void jv_number_text(const char *text, size_t length) {
    tree_puts("{\"number\":\"");
    tree_put(text, length);
    tree_puts("\"}");
}

static void jv_double(double value) { tree_printf("{\"number\":\"%.17g\"}", value); }

static void jv_string(const char *data, size_t length) {
    tree_puts("{\"string\":\"");
    tree_hex(data, length);
    tree_puts("\"}");
}

static void jv_key(int first, const char *key, size_t length) {
    tree_puts(first ? "[\"" : ",[\"");
    tree_hex(key, length);
    tree_puts("\",");
}

#endif
