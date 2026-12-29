// nlohmann/json 3.12.0 (single header, built here with ASan and UBSan): json::parse on the
// whole input, without comments. Integers are int64 or uint64, other numbers double; an
// integer literal beyond 64 bits becomes a double. Objects are std::map, so a duplicated
// member name keeps its last value and member order is lost (JSON objects are compared
// without order). Value shape of drivers/json.h.
#include "cxx.h"
#include "json.hpp"

using json = nlohmann::json;

static void value(std::string &out, const json &item) {
    switch (item.type()) {
    case json::value_t::null: out += "{\"null\":true}"; return;
    case json::value_t::boolean:
        out += item.get<bool>() ? "{\"bool\":true}" : "{\"bool\":false}";
        return;
    case json::value_t::number_integer:
        cxx_printf(out, "{\"number\":\"%" PRId64 "\"}", item.get<int64_t>());
        return;
    case json::value_t::number_unsigned:
        cxx_printf(out, "{\"number\":\"%" PRIu64 "\"}", item.get<uint64_t>());
        return;
    case json::value_t::number_float:
        cxx_printf(out, "{\"number\":\"%.17g\"}", item.get<double>());
        return;
    case json::value_t::string:
        out += "{\"string\":\"";
        cxx_hex(out, item.get_ref<const std::string &>());
        out += "\"}";
        return;
    case json::value_t::array: {
        out += "{\"array\":[";
        bool first = true;
        for (const json &child : item) {
            if (!first) out += ",";
            first = false;
            value(out, child);
        }
        out += "]}";
        return;
    }
    case json::value_t::object: {
        out += "{\"object\":[";
        bool first = true;
        for (auto member = item.begin(); member != item.end(); ++member) {
            out += first ? "[\"" : ",[\"";
            first = false;
            cxx_hex(out, member.key());
            out += "\",";
            value(out, member.value());
            out += "]";
        }
        out += "]}";
        return;
    }
    default: out += "{\"unknown\":true}";
    }
}

static bool decode(const std::string &data, std::string &out, std::string &error) {
    json root;
    try {
        root = json::parse(data.begin(), data.end(), nullptr, true, false);
    } catch (const json::exception &e) {
        error = e.what();
        return false;
    }
    value(out, root);
    return true;
}
