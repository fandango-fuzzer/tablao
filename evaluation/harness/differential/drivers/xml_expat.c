/* Expat 2.6.4 (csubjects/xml/expat, the vendored parser under test), instrumented, with
 * namespace processing as in csubjects/xml/harness.c: XML_ParserCreateNS with triplets, one
 * XML_Parse call per document. External entities are never read (no external-entity
 * handler, parameter-entity parsing left at XML_PARAM_ENTITY_PARSING_NEVER); internal entities
 * declared in an internal subset are expanded and default attributes are reported, as Expat
 * does by default. Output: drivers/xml.h. */
#include "expat.h"
#include "xml.h"

#define SEPARATOR '\x01'  /* not an XML 1.0 character, so it cannot occur in a name or URI */

/* An Expat name is "local", "URI SEP local" or "URI SEP local SEP prefix". */
static void split(const XML_Char *name, const char **uri, size_t *uri_length,
                  const char **local, size_t *local_length) {
    const char *first = strchr(name, SEPARATOR);
    if (!first) {
        *uri = "";
        *uri_length = 0;
        *local = name;
        *local_length = strlen(name);
        return;
    }
    const char *second = strchr(first + 1, SEPARATOR);
    *uri = name;
    *uri_length = (size_t)(first - name);
    *local = first + 1;
    *local_length = second ? (size_t)(second - first - 1) : strlen(first + 1);
}

static int in_dtd;

static void XMLCALL on_start(void *data, const XML_Char *name, const XML_Char **attributes) {
    (void)data;
    const char *uri, *local;
    size_t uri_length, local_length;
    split(name, &uri, &uri_length, &local, &local_length);
    xml_start(uri, uri_length, local, local_length);
    for (int i = 0; attributes[i]; i += 2) {
        split(attributes[i], &uri, &uri_length, &local, &local_length);
        xml_attribute(uri, uri_length, local, local_length, attributes[i + 1],
                      strlen(attributes[i + 1]));
    }
    xml_end_attributes();
}

static void XMLCALL on_end(void *data, const XML_Char *name) {
    (void)data;
    (void)name;
    xml_end();
}

static void XMLCALL on_text(void *data, const XML_Char *text, int length) {
    (void)data;
    xml_text(text, (size_t)length);
}

static void XMLCALL on_comment(void *data, const XML_Char *text) {
    (void)data;
    if (!in_dtd) xml_comment(text, strlen(text));
}

static void XMLCALL on_pi(void *data, const XML_Char *target, const XML_Char *text) {
    (void)data;
    if (!in_dtd) xml_pi(target, strlen(target), text, strlen(text));
}

static void XMLCALL on_doctype_start(void *data, const XML_Char *name, const XML_Char *system,
                                     const XML_Char *public_id, int internal) {
    (void)data, (void)name, (void)system, (void)public_id, (void)internal;
    in_dtd = 1;
}

static void XMLCALL on_doctype_end(void *data) {
    (void)data;
    in_dtd = 0;
}

static void decode_one(int index, unsigned char *data, size_t length) {
    XML_Parser parser = XML_ParserCreateNS(NULL, SEPARATOR);
    XML_SetReturnNSTriplet(parser, 1);
    XML_SetHashSalt(parser, 0x5eed);
    XML_SetElementHandler(parser, on_start, on_end);
    XML_SetCharacterDataHandler(parser, on_text);
    XML_SetCommentHandler(parser, on_comment);
    XML_SetProcessingInstructionHandler(parser, on_pi);
    XML_SetDoctypeDeclHandler(parser, on_doctype_start, on_doctype_end);
    in_dtd = 0;
    xml_begin_document();
    if (XML_Parse(parser, (const char *)data, (int)length, 1) != XML_STATUS_OK) {
        char message[200];
        snprintf(message, sizeof message, "line %lu: %s",
                 (unsigned long)XML_GetCurrentLineNumber(parser),
                 XML_ErrorString(XML_GetErrorCode(parser)));
        diff_reject(index, message);
    } else {
        xml_end_document();
        tree_emit(index);
    }
    XML_ParserFree(parser);
}

DIFF_MAIN(decode_one)
