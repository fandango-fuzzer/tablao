// tinyxml2 11.0.0, instrumented. A DOM parser without namespace processing (qualified names,
// xmlns attributes kept as attributes; the normalizer resolves the prefixes), entity and
// character references processed, and PEDANTIC_WHITESPACE, the mode that keeps every
// whitespace-only text node (the default mode drops them). tinyxml2 reads UTF-8 only and
// ignores the encoding declaration. It keeps a processing instruction, and the XML
// declaration, as an XMLDeclaration node holding the text between "<?" and "?>"; the target is
// the text up to the first whitespace character, and the XML declaration (the first node,
// target "xml") is not part of the value. DOCTYPE and other "<!" constructs are XMLUnknown
// nodes and are skipped. Output: drivers/xml.h, through drivers/xml_cxx.h.
#include "xml_cxx.h"
#include "tinyxml2.h"

using namespace tinyxml2;

static bool is_space(char c) { return c == ' ' || c == '\t' || c == '\r' || c == '\n'; }

static void walk(XmlEmitter &out, const XMLNode *node, bool top) {
    for (bool first = top; node; node = node->NextSibling(), first = false) {
        if (const XMLElement *element = node->ToElement()) {
            out.start(element->Name(), std::strlen(element->Name()));
            for (const XMLAttribute *a = element->FirstAttribute(); a; a = a->Next())
                out.attribute(a->Name(), std::strlen(a->Name()), a->Value(),
                              std::strlen(a->Value()));
            out.end_attributes();
            walk(out, element->FirstChild(), false);
            out.end();
        } else if (const XMLText *text = node->ToText()) {
            out.text(text->Value(), std::strlen(text->Value()));
        } else if (const XMLComment *comment = node->ToComment()) {
            out.comment(comment->Value(), std::strlen(comment->Value()));
        } else if (const XMLDeclaration *declaration = node->ToDeclaration()) {
            const char *content = declaration->Value();
            size_t length = std::strlen(content), target = 0;
            while (target < length && !is_space(content[target])) target++;
            if (first && target == 3 && !std::memcmp(content, "xml", 3)) continue;
            size_t rest = target < length ? target + 1 : length;
            out.pi(content, target, content + rest, length - rest);
        }
    }
}

static bool decode(const std::string &data, std::string &value) {
    XMLDocument document(true, PEDANTIC_WHITESPACE);
    if (document.Parse(data.data(), data.size()) != XML_SUCCESS) {
        value = document.ErrorStr() ? document.ErrorStr() : "parse error";
        return false;
    }
    XmlEmitter out;
    walk(out, document.FirstChild(), true);
    value = out.finish();
    return true;
}

int main(int argc, char **argv) { return xml_main(argc, argv, decode); }
