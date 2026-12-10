#include "lora_payload.h"

static uint8_t cap_confidence(uint8_t confidence)
{
    return confidence > 100u ? 100u : confidence;
}

void lora_payload_detected(uint8_t room_id, uint8_t confidence_percent,
                           uint8_t output[LORA_PAYLOAD_LENGTH])
{
    output[0] = room_id;
    output[1] = LORA_MESSAGE_FALL;
    output[2] = cap_confidence(confidence_percent);
}

void lora_payload_heartbeat(uint8_t room_id, uint8_t output[LORA_PAYLOAD_LENGTH])
{
    output[0] = room_id;
    output[1] = LORA_MESSAGE_HEARTBEAT;
    output[2] = 0;
}

uint8_t lora_payload_confidence_percent(uint16_t probability_permille)
{
    uint32_t percent = ((uint32_t)probability_permille + 5u) / 10u;
    return percent > 100u ? 100u : (uint8_t)percent;
}
