#include "blocksmith/codec.hpp"
#include <climits>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>

using Bytes = std::vector<std::byte>;
using blocksmith::DecodeState;
Bytes bytes(std::initializer_list<unsigned> input) {
    Bytes output;
    for (auto value : input) output.push_back(static_cast<std::byte>(value));
    return output;
}
void require(bool condition, const char* description) {
    if (!condition) throw std::runtime_error(description);
}
void varints() {
    const std::vector<std::pair<std::int32_t, Bytes>> vectors{
        {0, bytes({0})}, {1, bytes({1})}, {127, bytes({127})},
        {128, bytes({128,1})}, {255, bytes({255,1})}, {340, bytes({212,2})},
        {2097151, bytes({255,255,127})}, {2097152, bytes({128,128,128,1})},
        {INT32_MAX, bytes({255,255,255,255,7})},
        {-1, bytes({255,255,255,255,15})}, {INT32_MIN, bytes({128,128,128,128,8})}
    };
    for (const auto& [value, encoded] : vectors) {
        require(blocksmith::encode_varint(value) == encoded, "wrong VarInt encoding");
        auto result = blocksmith::decode_varint(encoded);
        require(result.state == DecodeState::complete && result.value == value &&
                result.consumed == encoded.size(), "wrong VarInt decoding/consumption");
        for (std::size_t n = 0; n < encoded.size(); ++n) {
            auto prefix = blocksmith::decode_varint(std::span(encoded).first(n));
            require(prefix.state == DecodeState::incomplete, "truncated VarInt is not incomplete");
        }
    }
    require(blocksmith::decode_varint(bytes({255,255,255,255,31})).state == DecodeState::invalid,
            "fifth-byte overflow not rejected");
    require(blocksmith::decode_varint(bytes({128,128,128,128,128})).state == DecodeState::invalid,
            "five continuation bytes not rejected");
    auto trailing = blocksmith::decode_varint(bytes({1,42}));
    require(trailing.consumed == 1 && trailing.value == 1, "decoder consumed following packet bytes");
}
void strings() {
    auto hello = bytes({5,104,101,108,108,111});
    require(blocksmith::encode_string("hello") == hello, "string must have byte-length prefix");
    auto result = blocksmith::decode_string(hello, 5);
    require(result.state == DecodeState::complete && result.value == "hello" && result.consumed == 6,
            "wrong string decode");
    require(blocksmith::decode_string(hello, 4).state == DecodeState::invalid, "string limit ignored");
    require(blocksmith::decode_string(bytes({0}), 0).state == DecodeState::complete, "empty string rejected");
    require(blocksmith::decode_string(bytes({3,97}), 3).state == DecodeState::incomplete,
            "partial string incorrectly accepted");
    require(blocksmith::decode_string(bytes({2,192,128}), 2).state == DecodeState::invalid,
            "overlong UTF-8 accepted");
    require(blocksmith::decode_string(bytes({3,237,160,128}), 3).state == DecodeState::invalid,
            "UTF-8 encoded surrogate accepted");
    const auto astral = bytes({4,240,159,152,128});
    require(blocksmith::decode_string(astral, 2).state == DecodeState::complete,
            "valid astral UTF-8 rejected");
    require(blocksmith::decode_string(astral, 1).state == DecodeState::invalid,
            "UTF-16 code-unit limit ignored");
}
void framing() {
    const auto a = bytes({0,1,2}), b = bytes({1,9});
    auto joined = bytes({3,0,1,2,2,1,9});
    for (std::size_t split = 0; split <= joined.size(); ++split) {
        blocksmith::FrameParser parser(32);
        auto first = parser.feed(std::span(joined).first(split));
        auto second = parser.feed(std::span(joined).subspan(split));
        first.insert(first.end(), second.begin(), second.end());
        require(first == std::vector<Bytes>{a,b}, "fragment/coalesce changed frame boundaries");
        require(parser.buffered() == 0, "fully consumed frames remain buffered");
    }
    blocksmith::FrameParser parser(32);
    require(parser.feed(bytes({3,0})).empty(), "incomplete frame emitted");
    require(parser.buffered() <= 4, "unexpected incomplete buffering");
    require(parser.feed(bytes({1,2})) == std::vector<Bytes>{a}, "partial frame lost");
    for (const auto& malformed : {bytes({0}), bytes({33}), bytes({255,255,255,255,15}),
                                 bytes({128,128,128,128,128})}) {
        bool rejected = false;
        try { blocksmith::FrameParser small(32); (void)small.feed(malformed); }
        catch (const std::runtime_error&) { rejected = true; }
        require(rejected, "invalid frame length accepted");
    }
}
int main(int argc, char** argv) {
    try {
        require(argc == 2, "stage argument required");
        const std::string stage = argv[1];
        if (stage == "07") varints();
        else if (stage == "08") strings();
        else if (stage == "09") framing();
        else throw std::runtime_error("unknown unit stage");
        std::cout << "protocol unit checks passed\n";
    } catch (const std::exception& error) {
        std::cerr << error.what() << '\n';
        return 1;
    }
}
