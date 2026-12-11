#pragma once
#include <string>
#include <cctype>

namespace jart {
inline std::string remove_inline_comments(std::string const& text) {
    std::string out;
    out.reserve(text.size());
    size_t pos = 0;
    while (true) {
        auto a = text.find('{', pos);
        if (a == std::string::npos) { out.append(text, pos, std::string::npos); break; }
        out.append(text, pos, a - pos);
        auto b = text.find('}', a + 1);
        if (b == std::string::npos) { out.append(text, a, std::string::npos); break; }
        bool keep = false;
        auto i = a + 1;
        while (i < b && std::isspace(static_cast<unsigned char>(text[i]))) ++i;
        if (i + 1 < b && text[i] == '=' && std::isdigit(static_cast<unsigned char>(text[i + 1]))) keep = true;
        for (i = a + 1; !keep && i < b; ++i) {
            if (text[i] == '{') keep = true;
            if (text[i] == '\\') {
                if (i + 1 < b && (text[i + 1] == 'N' || text[i + 1] == 'n' || text[i + 1] == 'h')) ++i;
                else keep = true;
            }
        }
        if (keep) out.append(text, a, b - a + 1);
        pos = b + 1;
    }
    return out;
}
}
