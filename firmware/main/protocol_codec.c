#include "protocol_codec.h"

// Compute the reflected CRC-32 used by the host and firmware codecs.
uint32_t protocol_crc32(const uint8_t *data, size_t length)
{
    uint32_t crc = UINT32_C(0xFFFFFFFF);            // Running CRC state before the final XOR.
    for (size_t i = 0; i < length; ++i) {           // Index of the input byte being processed.
        crc ^= data[i];
        for (unsigned bit = 0; bit < 8; ++bit)      // Index of the bit being processed.
            crc = (crc >> 1) ^ (UINT32_C(0xEDB88320) & (uint32_t)-(int32_t)(crc & 1));
    }
    return crc ^ UINT32_C(0xFFFFFFFF);
}

// Add sync, version, type, length, payload, and little-endian CRC fields.
size_t protocol_encode(protocol_type_t type, const uint8_t *payload, uint16_t length,
                       uint8_t *out, size_t capacity)
{
    if (out == NULL || (payload == NULL && length != 0) || length > PROTOCOL_MAX_PAYLOAD ||
        type < PROTOCOL_CSI || type > PROTOCOL_LOG || capacity < (size_t)length + PROTOCOL_FRAME_OVERHEAD)
        return 0;
    out[0] = PROTOCOL_SYNC_0; out[1] = PROTOCOL_SYNC_1;
    out[2] = PROTOCOL_VERSION; out[3] = (uint8_t)type;
    out[4] = (uint8_t)length; out[5] = (uint8_t)(length >> 8);
    for (uint16_t i = 0; i < length; ++i) out[6 + i] = payload[i]; // Copy payload bytes.
    uint32_t crc = protocol_crc32(out + 2, (size_t)length + 4); // CRC over version through payload.
    size_t end = (size_t)length + 6;                            // Offset where the CRC begins.
    out[end] = (uint8_t)crc; out[end + 1] = (uint8_t)(crc >> 8);
    out[end + 2] = (uint8_t)(crc >> 16); out[end + 3] = (uint8_t)(crc >> 24);
    return end + 4;
}
