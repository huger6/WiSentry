#include "protocol_codec.h"
#include <string.h>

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

void protocol_counter_add_sat(uint32_t *counter, uint32_t amount)
{
    if (counter == NULL) return;
    *counter = UINT32_MAX - *counter < amount ? UINT32_MAX : *counter + amount;
}

// Add sync, version, type, length, payload, and little-endian CRC fields.
size_t protocol_encode(protocol_type_t type, const uint8_t *payload, uint16_t length,
                       uint8_t *out, size_t capacity)
{
    if (out == NULL || (payload == NULL && length != 0) || length > PROTOCOL_MAX_PAYLOAD ||
        type < PROTOCOL_CSI || type > PROTOCOL_PROVISION_RESULT || capacity < (size_t)length + PROTOCOL_FRAME_OVERHEAD)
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

static void write_le(uint8_t *output, uint64_t value, size_t width)
{
    for (size_t index = 0; index < width; ++index)
        output[index] = (uint8_t)(value >> (index * 8));
}

static uint64_t read_le(const uint8_t *input, size_t width)
{
    uint64_t value = 0;
    for (size_t index = 0; index < width; ++index)
        value |= (uint64_t)input[index] << (index * 8);
    return value;
}

size_t protocol_status_encode(const protocol_status_t *status, uint8_t *payload, size_t capacity)
{
    if (status == NULL || payload == NULL || capacity < PROTOCOL_STATUS_PAYLOAD_SIZE ||
        status->state > PROTOCOL_STATE_RUNNING || status->wifi_connected > 1 ||
        (status->state == PROTOCOL_STATE_IDLE && status->session_id != 0))
        return 0;
    payload[0] = status->state;
    payload[1] = status->wifi_connected;
    write_le(payload + 2, status->uptime_us, 8);
    payload[10] = status->reason;
    write_le(payload + 11, status->session_id, 4);
    write_le(payload + 15, status->rx_bytes, 4);
    write_le(payload + 19, status->frames_ok, 4);
    write_le(payload + 23, status->crc_errors, 4);
    write_le(payload + 27, status->version_errors, 4);
    write_le(payload + 31, status->cmd_dropped, 4);
    write_le(payload + 35, status->ack_send_fail, 4);
    return PROTOCOL_STATUS_PAYLOAD_SIZE;
}

bool protocol_status_decode(const uint8_t *payload, size_t length, protocol_status_t *status)
{
    if (payload == NULL || status == NULL || length != PROTOCOL_STATUS_PAYLOAD_SIZE ||
        payload[0] > PROTOCOL_STATE_RUNNING || payload[1] > 1 ||
        (payload[0] == PROTOCOL_STATE_IDLE && read_le(payload + 11, 4) != 0))
        return false;
    *status = (protocol_status_t){
        .state = payload[0],
        .wifi_connected = payload[1],
        .uptime_us = read_le(payload + 2, 8),
        .reason = payload[10],
        .session_id = (uint32_t)read_le(payload + 11, 4),
        .rx_bytes = (uint32_t)read_le(payload + 15, 4),
        .frames_ok = (uint32_t)read_le(payload + 19, 4),
        .crc_errors = (uint32_t)read_le(payload + 23, 4),
        .version_errors = (uint32_t)read_le(payload + 27, 4),
        .cmd_dropped = (uint32_t)read_le(payload + 31, 4),
        .ack_send_fail = (uint32_t)read_le(payload + 35, 4),
    };
    return true;
}

void protocol_decoder_init(protocol_decoder_t *decoder)
{
    if (decoder != NULL) {
        decoder->used = 0;
        decoder->stats = (protocol_decoder_stats_t){0};
    }
}

protocol_decode_result_t protocol_decoder_feed(protocol_decoder_t *decoder, const uint8_t *data,
                                                size_t length, protocol_frame_callback_t callback,
                                                void *context)
{
    if (decoder == NULL || (data == NULL && length != 0)) return PROTOCOL_DECODE_BAD_LENGTH;
    protocol_decode_result_t result = PROTOCOL_DECODE_OK;
    for (size_t input = 0; input < length; ++input) {
        if (decoder->used == sizeof(decoder->bytes)) {
            memmove(decoder->bytes, decoder->bytes + 1, --decoder->used);
            result = PROTOCOL_DECODE_BAD_LENGTH;
        }
        decoder->bytes[decoder->used++] = data[input];
        for (;;) {
            size_t start = 0;
            while (start + 1 < decoder->used &&
                   !(decoder->bytes[start] == PROTOCOL_SYNC_0 && decoder->bytes[start + 1] == PROTOCOL_SYNC_1))
                ++start;
            if (start + 1 >= decoder->used) {
                bool keep = decoder->used && decoder->bytes[decoder->used - 1] == PROTOCOL_SYNC_0;
                if (keep) decoder->bytes[0] = PROTOCOL_SYNC_0;
                decoder->used = keep ? 1 : 0;
                break;
            }
            if (start) { memmove(decoder->bytes, decoder->bytes + start, decoder->used - start); decoder->used -= start; }
            if (decoder->used < 6) break;
            uint16_t payload_len = (uint16_t)decoder->bytes[4] | ((uint16_t)decoder->bytes[5] << 8);
            if (payload_len > PROTOCOL_MAX_PAYLOAD) {
                memmove(decoder->bytes, decoder->bytes + 1, --decoder->used);
                result = PROTOCOL_DECODE_BAD_LENGTH;
                continue;
            }
            size_t total = (size_t)payload_len + PROTOCOL_FRAME_OVERHEAD;
            if (decoder->used < total) break;
            uint32_t expected = (uint32_t)decoder->bytes[total-4] | ((uint32_t)decoder->bytes[total-3] << 8) |
                ((uint32_t)decoder->bytes[total-2] << 16) | ((uint32_t)decoder->bytes[total-1] << 24);
            uint32_t actual = protocol_crc32(decoder->bytes + 2, (size_t)payload_len + 4);
            if (expected != actual) {
                memmove(decoder->bytes, decoder->bytes + 1, --decoder->used);
                protocol_counter_add_sat(&decoder->stats.crc_errors, 1);
                result = PROTOCOL_DECODE_BAD_CRC;
                continue;
            }
            if (decoder->bytes[2] != PROTOCOL_VERSION) {
                protocol_counter_add_sat(&decoder->stats.version_errors, 1);
                result = PROTOCOL_DECODE_UNSUPPORTED_VERSION;
            }
            else if (decoder->bytes[3] < PROTOCOL_CSI || decoder->bytes[3] > PROTOCOL_PROVISION_RESULT) result = PROTOCOL_DECODE_BAD_LENGTH;
            else if (callback != NULL) {
                protocol_frame_t frame = { .type = decoder->bytes[3], .length = payload_len };
                if (payload_len) memcpy(frame.payload, decoder->bytes + 6, payload_len);
                callback(&frame, context);
            }
            memmove(decoder->bytes, decoder->bytes + total, decoder->used - total);
            decoder->used -= total;
        }
    }
    return result;
}
