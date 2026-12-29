// pugixml 1.16, instrumented. pugixml is a DOM parser without namespace processing, so
// elements and attributes are reported by their qualified names, xmlns attributes included,
// and the normalizer resolves the prefixes. Options: parse_default (CDATA, entity and
// character references, attribute whitespace converted to spaces, line ends normalized) plus
// comments, processing instructions and whitespace-only character data, which pugixml drops
// by default. The encoding is detected as pugixml does (byte-order mark, then the declaration:
// UTF-8 and ISO-8859-1 among others). The DOCTYPE is skipped (pugixml does not read DTDs).
// Output: drivers/xml.h, through drivers/xml_cxx.h.
#include "xml_cxx.h"
#include "pugixml.hpp"

static void walk(XmlEmitter &out, pugi::xml_node node) {
    for (; node; node = node.next_sibling()) {
        switch (node.type()) {
        case pugi::node_element:
            out.start(node.name(), std::strlen(node.name()));
            for (pugi::xml_attribute a = node.first_attribute(); a; a = a.next_attribute())
                out.attribute(a.name(), std::strlen(a.name()), a.value(), std::strlen(a.value()));
            out.end_attributes();
            walk(out, node.first_child());
            out.end();
            break;
        case pugi::node_pcdata:
        case pugi::node_cdata:
            out.text(node.value(), std::strlen(node.value()));
            break;
        case pugi::node_comment:
            out.comment(node.value(), std::strlen(node.value()));
            break;
        case pugi::node_pi:
            out.pi(node.name(), std::strlen(node.name()), node.value(), std::strlen(node.value()));
            break;
        default:
            break;
        }
    }
}

static bool decode(const std::string &data, std::string &value) {
    pugi::xml_document document;
    unsigned int options = pugi::parse_default | pugi::parse_comments | pugi::parse_pi |
                           pugi::parse_ws_pcdata;
    pugi::xml_parse_result result = document.load_buffer(data.data(), data.size(), options,
                                                         pugi::encoding_auto);
    if (!result) {
        value = "offset " + std::to_string((long)result.offset) + ": " + result.description();
        return false;
    }
    XmlEmitter out;
    walk(out, document.first_child());
    value = out.finish();
    return true;
}

int main(int argc, char **argv) { return xml_main(argc, argv, decode); }
