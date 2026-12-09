#include "lora_payload.h"

#define LORA_CONFIDENCE_MAX 100u                // Percent.
#define LORA_BYTE_MAX 255u                      // Largest value of one payload byte.

static uint8_t cap_confidence(uint8_t confidence_percent)
{
    return confidence_percent > LORA_CONFIDENCE_MAX ? (uint8_t)LORA_CONFIDENCE_MAX : confidence_percent;
}

static void encode(lora_message_type_t type, uint8_t room_id, uint8_t sequence, uint8_t value,
                   uint8_t detail, uint8_t output[LORA_PAYLOAD_LENGTH])
{
    output[0] = (uint8_t)type;
    output[1] = room_id;
    output[2] = sequence;
    output[3] = value;
    output[4] = detail;
}

void lora_payload_detected(uint8_t room_id, uint8_t sequence, uint8_t confidence_percent,
                           uint8_t output[LORA_PAYLOAD_LENGTH])
{
    encode(LORA_MESSAGE_FALL_DETECTED, room_id, sequence, cap_confidence(confidence_percent),
           (uint8_t)LORA_SEVERITY_NONE, output);
}

void lora_payload_assessed(uint8_t room_id, uint8_t sequence, uint8_t confidence_percent,
                           lora_severity_t severity, uint8_t output[LORA_PAYLOAD_LENGTH])
{
    if (severity != LORA_SEVERITY_RECOVERED && severity != LORA_SEVERITY_NO_RECOVERY)
        severity = LORA_SEVERITY_UNKNOWN;
    encode(LORA_MESSAGE_FALL_ASSESSED, room_id, sequence, cap_confidence(confidence_percent),
           (uint8_t)severity, output);
}

void lora_payload_heartbeat(uint8_t room_id, uint8_t sequence, uint16_t csi_rate_dhz, uint8_t flags,
                            uint8_t output[LORA_PAYLOAD_LENGTH])
{
    uint32_t rate_hz = ((uint32_t)csi_rate_dhz + 5u) / 10u; // Rounded to whole frames per second.
    if (rate_hz > LORA_BYTE_MAX)
        rate_hz = LORA_BYTE_MAX;
    encode(LORA_MESSAGE_HEARTBEAT, room_id, sequence, (uint8_t)rate_hz,
           (uint8_t)(flags & LORA_HEARTBEAT_FLAGS_MASK), output);
}

uint8_t lora_payload_confidence_percent(uint16_t probability_permille)
{
    uint32_t percent = ((uint32_t)probability_permille + 5u) / 10u; // Rounded half up.
    return percent > LORA_CONFIDENCE_MAX ? (uint8_t)LORA_CONFIDENCE_MAX : (uint8_t)percent;
}
