// The XML document shape of drivers/xml.h for the C++ drivers (pugixml, tinyxml2), with the
// driver line protocol of drivers/common.h and the fatal-signal handlers of drivers/crash.h.
#ifndef DIFF_XML_CXX_H
#define DIFF_XML_CXX_H

#include <cstdio>
#include <cstring>
#include <fstream>
#include <iterator>
#include <string>
#include <vector>

#include "crash.h"

class XmlEmitter {
  public:
    std::string out = "{\"doc\":[";

    void text(const char *data, size_t length) {
        if (!length) return;
        item();
        out += "{\"t\":";
        string(data, length);
        out += "}";
    }
    void comment(const char *data, size_t length) {
        item();
        out += "{\"m\":";
        string(data, length);
        out += "}";
    }
    void pi(const char *target, size_t target_length, const char *data, size_t length) {
        item();
        out += "{\"p\":[";
        string(target, target_length);
        out += ",";
        string(data, length);
        out += "]}";
    }
    // A qualified name: these parsers do no namespace processing.
    void start(const char *qname, size_t length) {
        item();
        out += "{\"q\":";
        string(qname, length);
        out += ",\"a\":[";
        separate.push_back(false);
    }
    void attribute(const char *qname, size_t length, const char *value, size_t value_length) {
        item();
        out += "[\"\",";
        string(qname, length);
        out += ",";
        string(value, value_length);
        out += "]";
    }
    void end_attributes() {
        out += "],\"c\":[";
        separate.back() = false;
    }
    void end() {
        out += "]}";
        separate.pop_back();
    }
    std::string finish() { return out + "]}"; }

  private:
    std::vector<bool> separate = {false};

    void item() {
        if (separate.back()) out += ",";
        separate.back() = true;
    }
    void string(const char *data, size_t length) {
        static const char digits[] = "0123456789abcdef";
        out += '"';
        for (size_t i = 0; i < length; i++) {
            unsigned char c = (unsigned char)data[i];
            out.push_back(digits[c >> 4]);
            out.push_back(digits[c & 15]);
        }
        out += '"';
    }
};

static void xml_reply(int index, const char *kind, const std::string &payload) {
    std::string line = std::to_string(index) + "\t" + kind + "\t";
    for (char c : payload) line.push_back(c == '\t' || c == '\n' ? ' ' : c);
    std::printf("%s\n", line.c_str());
    std::fflush(stdout);
}

// decode(data) returns true with the document in `value`, or false with a message.
template <typename Decode> static int xml_main(int argc, char **argv, Decode decode) {
    diff_install_crash_handlers();
    for (int i = 1; i < argc; i++) {
        std::ifstream file(argv[i], std::ios::binary);
        if (!file) {
            xml_reply(i - 1, "reject", "cannot read file");
            continue;
        }
        std::string data((std::istreambuf_iterator<char>(file)), std::istreambuf_iterator<char>());
        std::string value;
        bool ok = decode(data, value);
        xml_reply(i - 1, ok ? "ok" : "reject", value);
    }
    return 0;
}

#endif
