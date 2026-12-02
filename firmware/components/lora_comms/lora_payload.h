#pragma once

#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef enum {
    LORA_EVENT_HEARTBEAT = 0x00,
    LORA_EVENT_FALL = 0x01,
} lora_event_type_t;

void lora_payload_encode(uint8_t room_id, lora_event_type_t event_type,
                         uint8_t confidence_percent, uint8_t output[3]);
uint8_t lora_payload_confidence_percent(float probability);

#ifdef __cplusplus
}
#endif
