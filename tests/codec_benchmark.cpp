#include "blocksmith/codec.hpp"
#include <bit>
#include <chrono>
#include <cstdint>
#include <cstdlib>
#include <iostream>
#include <stdexcept>
#include <string>
#ifdef BLOCKSMITH_HAS_OPENMP
#include <omp.h>
#endif

int main(int argc, char** argv) {
    try {
        const std::uint64_t count = argc > 1 ? std::stoull(argv[1]) : 1000000;
        const std::uint64_t seed = argc > 2 ? std::stoull(argv[2]) : 340;
        const bool parallel = argc > 3 && std::string(argv[3]) == "parallel";
        if (count == 0 || count > 1000000000) throw std::invalid_argument("iteration bound");
#ifndef BLOCKSMITH_HAS_OPENMP
        if (parallel) { std::cerr << "unsupported: OpenMP unavailable\n"; return 3; }
#endif
        std::uint64_t checksum = 0;
        const auto start = std::chrono::steady_clock::now();
#ifdef BLOCKSMITH_HAS_OPENMP
#pragma omp parallel for reduction(+:checksum) if(parallel)
#endif
        for (std::uint64_t i = 0; i < count; ++i) {
            // An independently reproducible integer mixer, not a codec implementation.
            std::uint64_t value = seed + i * 0x9e3779b97f4a7c15ULL;
            value = (value ^ (value >> 30)) * 0xbf58476d1ce4e5b9ULL;
            value = (value ^ (value >> 27)) * 0x94d049bb133111ebULL;
            const auto input = std::bit_cast<std::int32_t>(static_cast<std::uint32_t>(value ^ (value >> 31)));
            const auto encoded = blocksmith::encode_varint(input);
            checksum += encoded.size();
            for (const auto byte : encoded) checksum += std::to_integer<unsigned>(byte);
        }
        const auto elapsed = std::chrono::duration_cast<std::chrono::nanoseconds>(
            std::chrono::steady_clock::now() - start).count();
        std::cout << "{\"iterations\":" << count << ",\"seed\":" << seed
                  << ",\"elapsed_ns\":" << elapsed << ",\"checksum\":" << checksum
                  << ",\"mode\":\"" << (parallel ? "parallel" : "serial") << "\"}\n";
        return 0;
    } catch (const std::exception& error) {
        std::cerr << "benchmark failed: " << error.what() << '\n';
        return 1;
    }
}
