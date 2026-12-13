#pragma once

// Three-byte application payload for WiSentry uplinks on FPort 2:
// byte 0 = room ID, byte 1 = event (0 heartbeat, 1 fall), byte 2 = confidence (0-100).

#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define LORA_PAYLOAD_LENGTH 3
#define LORA_PAYLOAD_FPORT 2
#define LORA_MESSAGE_HEARTBEAT 0x00
#define LORA_MESSAGE_FALL 0x01

void lora_payload_detected(uint8_t room_id, uint8_t confidence_percent,
                           uint8_t output[LORA_PAYLOAD_LENGTH]);
void lora_payload_heartbeat(uint8_t room_id, uint8_t output[LORA_PAYLOAD_LENGTH]);
uint8_t lora_payload_confidence_percent(uint16_t probability_permille);

#ifdef __cplusplus
}
#endif
