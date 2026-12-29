/* libxml2 2.15.4, instrumented, through its tree API (xmlCtxtReadMemory). The options make it
 * a non-validating processor that reads the internal subset as the XML specification asks
 * (entities substituted, default attributes added: XML_PARSE_NOENT | XML_PARSE_DTDATTR) and
 * never loads anything (XML_PARSE_NO_XXE, XML_PARSE_NONET). A document is rejected when it is
 * not well-formed or not namespace-well-formed (libxml2 reports namespace errors but still
 * builds a tree; ctxt->nsWellFormed records them). Output: drivers/xml.h. */
#include <libxml/parser.h>
#include <libxml/tree.h>
#include "xml.h"

static size_t length_of(const xmlChar *text) { return text ? strlen((const char *)text) : 0; }

static void walk(xmlNodePtr node) {
    for (; node; node = node->next) {
        switch (node->type) {
        case XML_ELEMENT_NODE: {
            const xmlChar *uri = node->ns ? node->ns->href : NULL;
            xml_start(uri, length_of(uri), node->name, length_of(node->name));
            for (xmlAttrPtr attribute = node->properties; attribute; attribute = attribute->next) {
                const xmlChar *attribute_uri = attribute->ns ? attribute->ns->href : NULL;
                xmlChar *value = xmlNodeGetContent((xmlNodePtr)attribute);
                xml_attribute(attribute_uri, length_of(attribute_uri), attribute->name,
                              length_of(attribute->name), value, length_of(value));
                xmlFree(value);
            }
            xml_end_attributes();
            walk(node->children);
            xml_end();
            break;
        }
        case XML_TEXT_NODE:
        case XML_CDATA_SECTION_NODE:
            xml_text(node->content, length_of(node->content));
            break;
        case XML_ENTITY_REF_NODE:
            walk(node->children);
            break;
        case XML_COMMENT_NODE:
            xml_comment(node->content, length_of(node->content));
            break;
        case XML_PI_NODE:
            xml_pi(node->name, length_of(node->name), node->content, length_of(node->content));
            break;
        default:  /* the DTD node and its declarations are not part of the compared value */
            break;
        }
    }
}

static void decode_one(int index, unsigned char *data, size_t length) {
    xmlParserCtxtPtr context = xmlNewParserCtxt();
    int options = XML_PARSE_NOENT | XML_PARSE_DTDATTR | XML_PARSE_NO_XXE | XML_PARSE_NONET |
                  XML_PARSE_NOERROR | XML_PARSE_NOWARNING;
    xmlDocPtr document = xmlCtxtReadMemory(context, (const char *)data, (int)length,
                                           "input.xml", NULL, options);
    if (!document || !context->wellFormed || !context->nsWellFormed) {
        const xmlError *error = xmlCtxtGetLastError(context);
        char message[300];
        snprintf(message, sizeof message, "%s%s",
                 document && context->wellFormed ? "namespace error: " : "",
                 error && error->message ? error->message : "not well-formed");
        diff_reject(index, message);
    } else {
        xml_begin_document();
        walk(document->children);
        xml_end_document();
        tree_emit(index);
    }
    if (document) xmlFreeDoc(document);
    xmlFreeParserCtxt(context);
}

DIFF_MAIN(decode_one)
