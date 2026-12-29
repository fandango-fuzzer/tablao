// simdjson (system package), DOM API, behind the driver line protocol (drivers/common.h) with
// the JSON value shape of drivers/json.h. simdjson keeps integers as int64 or uint64 and other
// numbers as double; object members keep their order and duplicates.
#include <cstdio>
#include <iterator>
#include <string>
#include <string_view>

#include "crash.h"
#include "simdjson.h"

using namespace simdjson;

static void hex(std::string &out, std::string_view data) {
    static const char digits[] = "0123456789abcdef";
    for (unsigned char c : data) {
        out.push_back(digits[c >> 4]);
        out.push_back(digits[c & 15]);
    }
}

static void value(std::string &out, dom::element item) {
    char buffer[64];
    switch (item.type()) {
    case dom::element_type::NULL_VALUE: out += "{\"null\":true}"; return;
    case dom::element_type::BOOL:
        out += bool(item) ? "{\"bool\":true}" : "{\"bool\":false}";
        return;
    case dom::element_type::INT64:
        snprintf(buffer, sizeof buffer, "{\"number\":\"%lld\"}", (long long)int64_t(item));
        out += buffer;
        return;
    case dom::element_type::UINT64:
        snprintf(buffer, sizeof buffer, "{\"number\":\"%llu\"}", (unsigned long long)uint64_t(item));
        out += buffer;
        return;
    case dom::element_type::DOUBLE:
        snprintf(buffer, sizeof buffer, "{\"number\":\"%.17g\"}", double(item));
        out += buffer;
        return;
    case dom::element_type::STRING:
        out += "{\"string\":\"";
        hex(out, std::string_view(item));
        out += "\"}";
        return;
    case dom::element_type::ARRAY: {
        out += "{\"array\":[";
        bool first = true;
        for (dom::element child : dom::array(item)) {
            if (!first) out += ",";
            first = false;
            value(out, child);
        }
        out += "]}";
        return;
    }
    case dom::element_type::OBJECT: {
        out += "{\"object\":[";
        bool first = true;
        for (dom::key_value_pair field : dom::object(item)) {
            out += first ? "[\"" : ",[\"";
            first = false;
            hex(out, field.key);
            out += "\",";
            value(out, field.value);
            out += "]";
        }
        out += "]}";
        return;
    }
    default:
        out += "{\"unknown\":true}";
    }
}

int main(int argc, char **argv) {
    diff_install_crash_handlers();
    dom::parser parser;
    for (int i = 1; i < argc; i++) {
        int index = i - 1;
        padded_string text;
        if (padded_string::load(argv[i]).get(text)) {
            printf("%d\treject\tcannot read file\n", index);
            fflush(stdout);
            continue;
        }
        dom::element root;
        error_code error = parser.parse(text).get(root);
        if (error) {
            printf("%d\treject\t%s\n", index, error_message(error));
        } else {
            std::string out;
            try {
                value(out, root);
                printf("%d\tok\t%s\n", index, out.c_str());
            } catch (const simdjson_error &e) {
                printf("%d\treject\t%s\n", index, e.what());
            }
        }
        fflush(stdout);
    }
    return 0;
}
