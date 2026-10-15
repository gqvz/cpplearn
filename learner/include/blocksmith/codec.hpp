#pragma once
#include <cstddef>
#include <cstdint>
#include <span>
#include <string>
#include <vector>

namespace blocksmith {
enum class DecodeState { complete, incomplete, invalid };
struct VarIntResult {
    DecodeState state;
    std::int32_t value{};
    std::size_t consumed{};
};

// Stages 07–09. Invalid input returns invalid, truncated input incomplete.
std::vector<std::byte> encode_varint(std::int32_t value);
VarIntResult decode_varint(std::span<const std::byte> input);
std::vector<std::byte> encode_string(const std::string& utf8);
struct StringResult {
    DecodeState state;
    std::string value;
    std::size_t consumed{};
};
// max_units counts Java UTF-16 code units, including two for astral characters.
StringResult decode_string(std::span<const std::byte> input, std::size_t max_units);

class FrameParser {
public:
    explicit FrameParser(std::size_t maximum = 2 * 1024 * 1024);
    // Emits payloads including packet ID. Preserves an incomplete trailing frame.
    // Throws std::runtime_error for zero/negative/oversize/invalid lengths.
    std::vector<std::vector<std::byte>> feed(std::span<const std::byte> input);
    std::size_t buffered() const noexcept;
private:
    std::size_t maximum_;
    std::vector<std::byte> pending_;
};
}
