#ifndef BLOCKSMITH_INVESTIGATION_CODEC_H
#define BLOCKSMITH_INVESTIGATION_CODEC_H
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
typedef struct PacketSlice { const uint8_t *data; uint32_t size; } PacketSlice;
int validate_slice(const PacketSlice *slice);
#ifdef __cplusplus
}
#endif
#endif
