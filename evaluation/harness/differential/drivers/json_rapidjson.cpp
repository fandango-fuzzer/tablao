// RapidJSON (commit 24b5e7a, header-only, built here with ASan and UBSan): Document::Parse
// on the whole input with kParseValidateEncodingFlag (RFC 8259 text is UTF-8; RapidJSON does
// not check it by default) and kParseFullPrecisionFlag (the default number conversion is a
// faster one that RapidJSON documents as not always correctly rounded; the comparison is of
// values, so the exact conversion is chosen). Integers are int64 or uint64, other numbers
// double; members keep their order and duplicates. Value shape of drivers/json.h.
#include "cxx.h"
#include "rapidjson/document.h"
#include "rapidjson/error/en.h"

static void value(std::string &out, const rapidjson::Value &item) {
    if (item.IsNull()) {
        out += "{\"null\":true}";
    } else if (item.IsBool()) {
        out += item.GetBool() ? "{\"bool\":true}" : "{\"bool\":false}";
    } else if (item.IsInt64()) {
        cxx_printf(out, "{\"number\":\"%" PRId64 "\"}", item.GetInt64());
    } else if (item.IsUint64()) {
        cxx_printf(out, "{\"number\":\"%" PRIu64 "\"}", item.GetUint64());
    } else if (item.IsNumber()) {
        cxx_printf(out, "{\"number\":\"%.17g\"}", item.GetDouble());
    } else if (item.IsString()) {
        out += "{\"string\":\"";
        cxx_hex(out, std::string_view(item.GetString(), item.GetStringLength()));
        out += "\"}";
    } else if (item.IsArray()) {
        out += "{\"array\":[";
        bool first = true;
        for (const auto &child : item.GetArray()) {
            if (!first) out += ",";
            first = false;
            value(out, child);
        }
        out += "]}";
    } else if (item.IsObject()) {
        out += "{\"object\":[";
        bool first = true;
        for (const auto &member : item.GetObject()) {
            out += first ? "[\"" : ",[\"";
            first = false;
            cxx_hex(out, std::string_view(member.name.GetString(), member.name.GetStringLength()));
            out += "\",";
            value(out, member.value);
            out += "]";
        }
        out += "]}";
    } else {
        out += "{\"unknown\":true}";
    }
}

static bool decode(const std::string &data, std::string &out, std::string &error) {
    rapidjson::Document document;
    document.Parse<rapidjson::kParseValidateEncodingFlag | rapidjson::kParseFullPrecisionFlag>(
        data.data(), data.size());
    if (document.HasParseError()) {
        error = rapidjson::GetParseError_En(document.GetParseError());
        return false;
    }
    value(out, document);
    return true;
}
