#pragma once

// Definitions for the versioned binary frames sent over USB Serial/JTAG.

#include <stddef.h>
#include <stdbool.h>
#include <stdint.h>

#define PROTOCOL_SYNC_0 0xC3
#define PROTOCOL_SYNC_1 0x5A
#define PROTOCOL_VERSION 2
#define PROTOCOL_MAX_PAYLOAD 1024
#define PROTOCOL_FRAME_OVERHEAD 10

typedef enum {
    PROTOCOL_CSI = 1,                               // CSI sample payload.
    PROTOCOL_STAT = 2,                              // Diagnostic statistics payload.
    PROTOCOL_LOG = 3,                               // ESP-IDF log payload.
    PROTOCOL_START = 4,
    PROTOCOL_STOP = 5,
    PROTOCOL_HEARTBEAT = 6,
    PROTOCOL_START_ACK = 7,
    PROTOCOL_STATUS = 8,
    PROTOCOL_PROVISION = 9,                         // Setup request (docs/provisioning.md).
    PROTOCOL_PROVISION_RESULT = 10                  // Its response.
} protocol_type_t;

typedef enum { PROTOCOL_START_OK = 0, PROTOCOL_START_NOT_READY = 1,
               PROTOCOL_START_BUSY = 2, PROTOCOL_START_BAD_CONFIG = 3 } protocol_start_status_t;
typedef enum { PROTOCOL_STATE_IDLE = 0, PROTOCOL_STATE_RUNNING = 1 } protocol_state_t;
typedef enum { PROTOCOL_REASON_NONE = 0, PROTOCOL_REASON_HOST_STOP = 1,
               PROTOCOL_REASON_HEARTBEAT_TIMEOUT = 2, PROTOCOL_REASON_WIFI_LOST = 3 } protocol_status_reason_t;

enum { PROTOCOL_STATUS_PAYLOAD_SIZE = 39 };
typedef struct {
    uint8_t state;
    uint8_t wifi_connected;
    uint64_t uptime_us;
    uint8_t reason;
    uint32_t session_id;
    uint32_t rx_bytes;
    uint32_t frames_ok;
    uint32_t crc_errors;
    uint32_t version_errors;
    uint32_t cmd_dropped;
    uint32_t ack_send_fail;
} protocol_status_t;

typedef struct {
    uint32_t crc_errors;
    uint32_t version_errors;
} protocol_decoder_stats_t;

size_t protocol_status_encode(const protocol_status_t *status, uint8_t *payload, size_t capacity);
bool protocol_status_decode(const uint8_t *payload, size_t length, protocol_status_t *status);

typedef enum { PROTOCOL_DECODE_OK = 0, PROTOCOL_DECODE_BAD_CRC = 1,
               PROTOCOL_DECODE_UNSUPPORTED_VERSION = 2, PROTOCOL_DECODE_BAD_LENGTH = 3 } protocol_decode_result_t;
typedef struct { uint8_t type; uint16_t length; uint8_t payload[PROTOCOL_MAX_PAYLOAD]; } protocol_frame_t;
typedef struct {
    uint8_t bytes[PROTOCOL_MAX_PAYLOAD + PROTOCOL_FRAME_OVERHEAD];
    size_t used;
    protocol_decoder_stats_t stats;
} protocol_decoder_t;
typedef void (*protocol_frame_callback_t)(const protocol_frame_t *frame, void *context);

void protocol_decoder_init(protocol_decoder_t *decoder);
void protocol_counter_add_sat(uint32_t *counter, uint32_t amount);
protocol_decode_result_t protocol_decoder_feed(protocol_decoder_t *decoder, const uint8_t *data,
    size_t length, protocol_frame_callback_t callback, void *context);

// Calculate the CRC-32/ISO-HDLC checksum used by protocol frames.
uint32_t protocol_crc32(const uint8_t *data, size_t length); // Input bytes and their length.

// Encode a complete frame and return its size, or zero when the arguments do
// not fit the protocol or output buffer.
size_t protocol_encode(protocol_type_t type, const uint8_t *payload, uint16_t length,
                       uint8_t *output, size_t capacity); // Frame data and output buffer.
