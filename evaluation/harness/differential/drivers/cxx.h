// Helpers of the C++ drivers (nlohmann/json, RapidJSON): the line protocol of
// drivers/common.h and the crash handlers of drivers/crash.h. A driver implements
// `bool decode(const std::string &data, std::string &out, std::string &error)`, which fills
// `out` with the JSON value or `error` with a rejection message; an exception that escapes
// it is reported as a crash, like a panic in the Go and Rust drivers.
#ifndef DIFF_CXX_H
#define DIFF_CXX_H

#include <cinttypes>
#include <cstdarg>
#include <cstdio>
#include <exception>
#include <fstream>
#include <iterator>
#include <sstream>
#include <string>
#include <string_view>

#include "crash.h"

static void cxx_hex(std::string &out, std::string_view data) {
    static const char digits[] = "0123456789abcdef";
    for (unsigned char c : data) {
        out.push_back(digits[c >> 4]);
        out.push_back(digits[c & 15]);
    }
}

static std::string cxx_clean(std::string text) {
    for (char &c : text)
        if (c == '\t' || c == '\n' || c == '\r') c = ' ';
    if (text.size() > 300) text.resize(300);
    return text;
}

static void cxx_printf(std::string &out, const char *format, ...)
    __attribute__((format(printf, 2, 3)));
static void cxx_printf(std::string &out, const char *format, ...) {
    char buffer[128];
    va_list args;
    va_start(args, format);
    int length = vsnprintf(buffer, sizeof buffer, format, args);
    va_end(args);
    out.append(buffer, (size_t)(length < 0 ? 0 : length));
}

static bool decode(const std::string &data, std::string &out, std::string &error);

int main(int argc, char **argv) {
    diff_install_crash_handlers();
    for (int i = 1; i < argc; i++) {
        int index = i - 1;
        std::ifstream file(argv[i], std::ios::binary);
        if (!file) {
            printf("%d\treject\tcannot read file\n", index);
            fflush(stdout);
            continue;
        }
        std::string data((std::istreambuf_iterator<char>(file)), std::istreambuf_iterator<char>());
        std::string out, error;
        try {
            if (decode(data, out, error)) printf("%d\tok\t%s\n", index, out.c_str());
            else printf("%d\treject\t%s\n", index, cxx_clean(error).c_str());
        } catch (const std::exception &e) {
            printf("%d\tcrash\tc++ exception: %s\n", index, cxx_clean(e.what()).c_str());
        } catch (...) {
            printf("%d\tcrash\tc++ exception\n", index);
        }
        fflush(stdout);
    }
    return 0;
}

#endif
