#pragma once

// Definitions for the versioned binary frames sent over USB Serial/JTAG.

#include <stddef.h>
#include <stdint.h>

#define PROTOCOL_SYNC_0 0xC3
#define PROTOCOL_SYNC_1 0x5A
#define PROTOCOL_VERSION 1
#define PROTOCOL_MAX_PAYLOAD 1024
#define PROTOCOL_FRAME_OVERHEAD 10

typedef enum {
    PROTOCOL_CSI = 1,                               // CSI sample payload.
    PROTOCOL_STAT = 2,                              // Diagnostic statistics payload.
    PROTOCOL_LOG = 3                                // ESP-IDF log payload.
} protocol_type_t;

// Calculate the CRC-32/ISO-HDLC checksum used by protocol frames.
uint32_t protocol_crc32(const uint8_t *data, size_t length); // Input bytes and their length.

// Encode a complete frame and return its size, or zero when the arguments do
// not fit the protocol or output buffer.
size_t protocol_encode(protocol_type_t type, const uint8_t *payload, uint16_t length,
                       uint8_t *output, size_t capacity); // Frame data and output buffer.
