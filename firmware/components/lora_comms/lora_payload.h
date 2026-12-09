#pragma once

// LoRaWAN application payload of the receiver's messages (docs/lorawan_test.md). Pure C with
// no ESP-IDF headers, so the host tests compile the same file.
//
// Layout v2: 5 bytes on FPort 2 (FPort 1 carried the 3-byte v1 payload).
//   byte 0  message type (lora_message_type_t)
//   byte 1  room ID (WISENTRY_LORA_ROOM_ID)
//   byte 2  fall: event number, shared by its detected and assessed messages;
//           heartbeat: heartbeat counter. Both wrap at 256.
//   byte 3  fall: confidence in percent (0-100); heartbeat: CSI frames per second (0-255)
//   byte 4  assessed: severity (lora_severity_t); heartbeat: flags (LORA_HEARTBEAT_*);
//           detected: 0

#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define LORA_PAYLOAD_LENGTH 5                   // Bytes in every message.
#define LORA_PAYLOAD_FPORT 2                    // LoRaWAN application port of layout v2.

typedef enum {
    LORA_MESSAGE_HEARTBEAT = 0x00,
    LORA_MESSAGE_FALL_DETECTED = 0x01,
    LORA_MESSAGE_FALL_ASSESSED = 0x02,
} lora_message_type_t;

// Same values as uplink_severity_t in the backend messages.
typedef enum {
    LORA_SEVERITY_NONE = 0,                     // Detected messages only.
    LORA_SEVERITY_UNKNOWN = 1,
    LORA_SEVERITY_RECOVERED = 2,
    LORA_SEVERITY_NO_RECOVERY = 3,
} lora_severity_t;

#define LORA_HEARTBEAT_MODEL_LOADED (1u << 0)   // A model package is loaded and running.
#define LORA_HEARTBEAT_DETECTING (1u << 1)      // A window ran within the last 2 s.
#define LORA_HEARTBEAT_INCOMPATIBLE (1u << 2)   // Most CSI frames of the last period had the wrong length.
#define LORA_HEARTBEAT_WIFI_CONNECTED (1u << 3) // Connected to the access point (the CSI source).
#define LORA_HEARTBEAT_BOOT (1u << 4)           // First heartbeat after a reset.
#define LORA_HEARTBEAT_FLAGS_MASK 0x1Fu         // All defined flags.

// A new alarm. Confidence above 100 is sent as 100.
void lora_payload_detected(uint8_t room_id, uint8_t sequence, uint8_t confidence_percent,
                           uint8_t output[LORA_PAYLOAD_LENGTH]);

// The severity of alarm `sequence`. A severity other than unknown, recovered or no_recovery
// is sent as unknown.
void lora_payload_assessed(uint8_t room_id, uint8_t sequence, uint8_t confidence_percent,
                           lora_severity_t severity, uint8_t output[LORA_PAYLOAD_LENGTH]);

// Receiver status. `csi_rate_dhz` is frames per second x10, sent rounded to whole frames per
// second (at most 255). Undefined flag bits are cleared.
void lora_payload_heartbeat(uint8_t room_id, uint8_t sequence, uint16_t csi_rate_dhz, uint8_t flags,
                            uint8_t output[LORA_PAYLOAD_LENGTH]);

// Probability in permille, rounded to percent and capped at 100.
uint8_t lora_payload_confidence_percent(uint16_t probability_permille);

#ifdef __cplusplus
}
#endif
