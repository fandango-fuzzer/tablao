/* XML documents in the JSON the harness reads (harness/differential/xmldiff.py normalizes it
 * into the canonical infoset). Every string is the hex of its UTF-8 bytes.
 *
 *   {"doc":[node,...]}
 *   element, from a parser with namespace processing:
 *     {"e":["<namespace URI>","<local name>"],"a":[["<URI>","<local>","<value>"],...],"c":[...]}
 *   element, from a parser without it (the normalizer resolves the prefixes):
 *     {"q":"<qualified name>","a":[["","<qualified name>","<value>"],...],"c":[...]}
 *   character data (text and CDATA sections, in any number of pieces): {"t":"<hex>"}
 *   comment: {"m":"<hex>"}       processing instruction: {"p":["<target>","<data>"]}
 *
 * Namespace declarations are not reported by parsers with namespace processing. The document
 * is collected in the tree.h buffer and printed only once the whole input parsed. */
#ifndef DIFF_XML_H
#define DIFF_XML_H

#include "tree.h"

static unsigned char *xml_separate;  /* per open list: 1 once it holds an item */
static size_t xml_depth, xml_capacity;
static int xml_in_attributes;

static void xml_item(void) {
    if (xml_separate[xml_depth]) tree_puts(",");
    xml_separate[xml_depth] = 1;
}

static void xml_push(void) {
    if (++xml_depth >= xml_capacity) {
        xml_capacity = xml_capacity ? xml_capacity * 2 : 64;
        xml_separate = realloc(xml_separate, xml_capacity);
    }
    xml_separate[xml_depth] = 0;
}

static void xml_begin_document(void) {
    tree_reset();
    xml_depth = 0;
    if (!xml_separate) {
        xml_capacity = 64;
        xml_separate = malloc(xml_capacity);
    }
    xml_separate[0] = 0;
    xml_in_attributes = 0;
    tree_puts("{\"doc\":[");
}

static void xml_end_document(void) { tree_puts("]}"); }

static void xml_string(const void *data, size_t length) {
    tree_puts("\"");
    tree_hex(data, length);
    tree_puts("\"");
}

static void xml_text(const void *data, size_t length) {
    if (!length) return;
    xml_item();
    tree_puts("{\"t\":");
    xml_string(data, length);
    tree_puts("}");
}

static void xml_comment(const void *data, size_t length) {
    xml_item();
    tree_puts("{\"m\":");
    xml_string(data, length);
    tree_puts("}");
}

static void xml_pi(const void *target, size_t target_length, const void *data, size_t length) {
    xml_item();
    tree_puts("{\"p\":[");
    xml_string(target, target_length);
    tree_puts(",");
    xml_string(data, length);
    tree_puts("]}");
}

/* An element starts: then its attributes, then xml_end_attributes, its content, xml_end. */
static void xml_start(const void *uri, size_t uri_length, const void *local, size_t length) {
    xml_item();
    tree_puts("{\"e\":[");
    xml_string(uri, uri_length);
    tree_puts(",");
    xml_string(local, length);
    tree_puts("],\"a\":[");
    xml_push();
    xml_in_attributes = 1;
}

static void xml_start_qualified(const void *qname, size_t length) {
    xml_item();
    tree_puts("{\"q\":");
    xml_string(qname, length);
    tree_puts(",\"a\":[");
    xml_push();
    xml_in_attributes = 1;
}

static void xml_attribute(const void *uri, size_t uri_length, const void *local,
                          size_t local_length, const void *value, size_t value_length) {
    xml_item();
    tree_puts("[");
    xml_string(uri, uri_length);
    tree_puts(",");
    xml_string(local, local_length);
    tree_puts(",");
    xml_string(value, value_length);
    tree_puts("]");
}

static void xml_end_attributes(void) {
    tree_puts("],\"c\":[");
    xml_separate[xml_depth] = 0;
    xml_in_attributes = 0;
}

static void xml_end(void) {
    tree_puts("]}");
    if (xml_depth) xml_depth--;
}

#endif
