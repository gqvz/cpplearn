#ifndef BLOCKSMITH_STAGE59A_CODEC_H
#define BLOCKSMITH_STAGE59A_CODEC_H
#include <cstdint>
#include <string>
bool read_record_at(const std::string& path, std::uint64_t count, std::uint64_t index, std::uint64_t record_size, std::string& out);
#endif
