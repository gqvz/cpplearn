#include "blocksmith/codec.hpp"
#include <stdexcept>

std::vector<std::byte> blocksmith::encode_varint(std::int32_t) {
    throw std::logic_error("stage 07: implement encode_varint");
}
blocksmith::VarIntResult blocksmith::decode_varint(std::span<const std::byte>) {
    throw std::logic_error("stage 07: implement decode_varint");
}
std::vector<std::byte> blocksmith::encode_string(const std::string&) {
    throw std::logic_error("stage 08: implement encode_string");
}
blocksmith::StringResult blocksmith::decode_string(std::span<const std::byte>, std::size_t) {
    throw std::logic_error("stage 08: implement decode_string");
}
blocksmith::FrameParser::FrameParser(std::size_t maximum) : maximum_(maximum) {}
std::vector<std::vector<std::byte>> blocksmith::FrameParser::feed(std::span<const std::byte>) {
    throw std::logic_error("stage 09: implement FrameParser::feed");
}
std::size_t blocksmith::FrameParser::buffered() const noexcept { return pending_.size(); }
