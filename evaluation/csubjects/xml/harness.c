/* Coverage harness for Expat 2.6.4 (libexpat), driven on XML documents.
 *
 * Parses each file named on argv in one XML_Parse call with namespace processing enabled
 * (XML_ParserCreateNS, prefixes reported as triplets) and a handler for every content event the
 * bounded XML subset produces: start/end element (walking every attribute), character data,
 * CDATA section start/end, comment, processing instruction, namespace declaration start/end and
 * the XML declaration. Those handlers are where the spec's islands (attributes, text, child
 * elements, CDATA, comment, PI, namespaces) reach different Expat code. External entities are
 * never loaded (no external-entity handler, parameter-entity parsing left at NEVER), and the hash
 * salt is fixed so no entropy is read and runs are deterministic.
 *
 * Returns nonzero if ANY input cannot be read or is not well-formed according to Expat.
 * The vendored library lives in expat/ (the llvm-cov coverage scope), with a hand-written
 * minimal expat/expat_config.h. Build (as scripts/build_parsers.sh does):
 *
 *   clang -fprofile-instr-generate -fcoverage-mapping -O0 -g -I expat \
 *         expat/xmlparse.c expat/xmlrole.c expat/xmltok.c harness.c -o xml_harness
 */
#include "expat.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef struct {
    unsigned long events;
    unsigned long checksum;
    int depth;
    int max_depth;
} Walk;

static void mix(Walk *w, const XML_Char *s, size_t n) {
    for (size_t i = 0; i < n; i++) w->checksum = w->checksum * 31u + (unsigned char)s[i];
}

static void mix_str(Walk *w, const XML_Char *s) {
    if (s) mix(w, s, strlen(s));
}

static void XMLCALL on_start(void *ud, const XML_Char *name, const XML_Char **atts) {
    Walk *w = ud;
    w->events++;
    mix_str(w, name);
    for (int i = 0; atts[i]; i += 2) {
        mix_str(w, atts[i]);
        mix_str(w, atts[i + 1]);
    }
    if (++w->depth > w->max_depth) w->max_depth = w->depth;
}

static void XMLCALL on_end(void *ud, const XML_Char *name) {
    Walk *w = ud;
    w->events++;
    mix_str(w, name);
    w->depth--;
}

static void XMLCALL on_chars(void *ud, const XML_Char *s, int len) {
    Walk *w = ud;
    w->events++;
    mix(w, s, (size_t)len);
}

static void XMLCALL on_cdata_start(void *ud) { ((Walk *)ud)->events++; }
static void XMLCALL on_cdata_end(void *ud) { ((Walk *)ud)->events++; }

static void XMLCALL on_comment(void *ud, const XML_Char *data) {
    Walk *w = ud;
    w->events++;
    mix_str(w, data);
}

static void XMLCALL on_pi(void *ud, const XML_Char *target, const XML_Char *data) {
    Walk *w = ud;
    w->events++;
    mix_str(w, target);
    mix_str(w, data);
}

static void XMLCALL on_ns_start(void *ud, const XML_Char *prefix, const XML_Char *uri) {
    Walk *w = ud;
    w->events++;
    mix_str(w, prefix);
    mix_str(w, uri);
}

static void XMLCALL on_ns_end(void *ud, const XML_Char *prefix) {
    Walk *w = ud;
    w->events++;
    mix_str(w, prefix);
}

static void XMLCALL on_xml_decl(void *ud, const XML_Char *version, const XML_Char *encoding,
                                int standalone) {
    Walk *w = ud;
    w->events++;
    mix_str(w, version);
    mix_str(w, encoding);
    w->checksum += (unsigned long)(standalone + 1);
}

/* 0 if the buffer is a well-formed XML document according to Expat. */
static int parse_one(const char *buf, int len) {
    XML_Parser p = XML_ParserCreateNS(NULL, '|');
    if (!p) return 1;
    Walk w = {0, 0, 0, 0};
    XML_SetHashSalt(p, 0x41726368UL); /* fixed salt: deterministic, no entropy read */
    XML_SetUserData(p, &w);
    XML_SetReturnNSTriplet(p, XML_TRUE);
    XML_SetElementHandler(p, on_start, on_end);
    XML_SetCharacterDataHandler(p, on_chars);
    XML_SetCdataSectionHandler(p, on_cdata_start, on_cdata_end);
    XML_SetCommentHandler(p, on_comment);
    XML_SetProcessingInstructionHandler(p, on_pi);
    XML_SetNamespaceDeclHandler(p, on_ns_start, on_ns_end);
    XML_SetXmlDeclHandler(p, on_xml_decl);
    XML_SetParamEntityParsing(p, XML_PARAM_ENTITY_PARSING_NEVER);
    int failed = XML_Parse(p, buf, len, XML_TRUE) != XML_STATUS_OK;
    if (!failed && (w.depth != 0 || w.max_depth < 1)) failed = 1;
    XML_ParserFree(p);
    return failed;
}

int main(int argc, char **argv) {
    int failures = 0;
    for (int i = 1; i < argc; i++) {
        FILE *f = fopen(argv[i], "rb");
        if (!f) { failures++; continue; }
        if (fseek(f, 0, SEEK_END)) { fclose(f); failures++; continue; }
        long n = ftell(f);
        if (n <= 0 || n > (1L << 30) || fseek(f, 0, SEEK_SET)) { fclose(f); failures++; continue; }
        char *b = malloc((size_t)n);
        if (!b) { fclose(f); failures++; continue; }
        size_t got = fread(b, 1, (size_t)n, f);
        fclose(f);
        if (got != (size_t)n || parse_one(b, (int)got)) failures++;
        free(b);
    }
    return failures ? 1 : 0;
}
