/*
    MIT License

    Copyright (c) 2024 RT64 Contributors

    Permission is hereby granted, free of charge, to any person obtaining a copy
    of this software and associated documentation files (the "Software"), to deal
    in the Software without restriction, including without limitation the rights
    to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
    copies of the Software, and to permit persons to whom the Software is
    furnished to do so, subject to the following conditions:

    The above copyright notice and this permission notice shall be included in all
    copies or substantial portions of the Software.

    THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
    IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
    FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT.
*/

#include <algorithm>
#include <cctype>
#include <cstdio>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <string>
#include <vector>
#include <zstd.h>

static std::vector<char> read_file(const char* path) {
    std::ifstream input_file{path, std::ios::binary};
    if (!input_file.good()) return {};
    input_file.seekg(0, std::ios::end);
    const auto length = input_file.tellg();
    if (length <= 0) return {};
    std::vector<char> data(static_cast<size_t>(length));
    input_file.seekg(0, std::ios::beg);
    input_file.read(data.data(), static_cast<std::streamsize>(data.size()));
    if (!input_file) return {};
    return data;
}

static void create_parent_if_needed(const char* path) {
    const auto parent = std::filesystem::path{path}.parent_path();
    if (!parent.empty()) std::filesystem::create_directories(parent);
}

int main(int argc, const char** argv) {
    if (argc != 6) {
        std::fprintf(stderr, "Usage: %s [input] [array] [none|zstd] [output.c] [output.h]\n", argv[0]);
        return EXIT_FAILURE;
    }

    const char* input_path = argv[1];
    const char* array_name = argv[2];
    std::string compression = argv[3];
    const char* output_c = argv[4];
    const char* output_h = argv[5];

    auto contents = read_file(input_path);
    if (contents.empty()) {
        std::fprintf(stderr, "Failed to read non-empty input file: %s\n", input_path);
        return EXIT_FAILURE;
    }

    std::transform(compression.begin(), compression.end(), compression.begin(),
                   [](unsigned char ch) { return static_cast<char>(std::tolower(ch)); });
    std::vector<char> compressed;
    if (compression == "zstd") {
        compressed.resize(ZSTD_compressBound(contents.size()));
        const size_t result = ZSTD_compress(compressed.data(), compressed.size(),
                                            contents.data(), contents.size(), ZSTD_maxCLevel());
        if (ZSTD_isError(result)) {
            std::fprintf(stderr, "ZSTD_compress failed: %s\n", ZSTD_getErrorName(result));
            return EXIT_FAILURE;
        }
        compressed.resize(result);
    } else if (compression != "none") {
        std::fprintf(stderr, "Unknown compression type: %s\n", compression.c_str());
        return EXIT_FAILURE;
    }

    const auto& output = compressed.empty() ? contents : compressed;
    create_parent_if_needed(output_c);
    create_parent_if_needed(output_h);

    {
        std::ofstream file{output_c};
        if (!file) return EXIT_FAILURE;
        file << "extern unsigned char " << array_name << "[" << output.size() << "];\n";
        file << "unsigned char " << array_name << "[" << output.size() << "] = {";
        for (size_t i = 0; i < output.size(); ++i) {
            if ((i % 16) == 0) file << "\n    ";
            file << static_cast<unsigned int>(static_cast<unsigned char>(output[i]));
            if (i + 1 != output.size()) file << ", ";
        }
        file << "\n};\n";
        if (!compressed.empty()) {
            file << "extern unsigned long long " << array_name << "_uncompressed_size;\n";
            file << "unsigned long long " << array_name << "_uncompressed_size = " << contents.size() << ";\n";
        }
    }

    {
        std::ofstream file{output_h};
        if (!file) return EXIT_FAILURE;
        file << "#ifdef __cplusplus\nextern \"C\" {\n#endif\n";
        file << "extern unsigned char " << array_name << "[" << output.size() << "];\n";
        if (!compressed.empty()) {
            file << "extern unsigned long long " << array_name << "_uncompressed_size;\n";
        }
        file << "#ifdef __cplusplus\n}\n#endif\n";
    }
    return EXIT_SUCCESS;
}
