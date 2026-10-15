#include <ranges>

#include "blocksmith/lab.hpp"
#include <stdexcept>

// Stage 01: Startup and configuration
// Read the lesson and implement this companion exercise.
std::string blocksmith::solve(std::string_view input) {
    int32_t players{0};
    ushort port{25565};
    std::string addr{"127.0.0.1"};

    for (const auto segment : std::ranges::views::split(input, '\n')) {
        const auto kv = std::ranges::views::split(segment, "=");

    }
}
