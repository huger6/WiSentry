#pragma once

// LoRaWAN EU868 uplinks through the SX1276 (RadioLib, ABP, LoRaWAN 1.0.x). lora_manager_start
// checks the credentials and starts a task that brings the radio and the session up, then
// sends queued payloads as unconfirmed uplinks on FPort LORA_PAYLOAD_FPORT, within the
// duty-cycle budget. Fall payloads are sent three times with spacing and channel rotation.
// Callers never block. The session (frame counters) is kept in NVS.

#include <stdbool.h>
#include <stdint.h>
#include "esp_err.h"
#include "lora_payload.h"

#ifdef __cplusplus
extern "C" {
#endif

// Start the LoRa task. ESP_ERR_INVALID_STATE without ABP credentials (lora_secrets.h). The
// radio starts inside the task and is retried until it answers; payloads queued meanwhile
// wait for it.
esp_err_t lora_manager_start(void);

// The radio and the ABP session are up.
bool lora_manager_ready(void);

// Queue one payload for an uplink with zero wait. Fall alerts are protected by a 20 s
// event cooldown; ordinary messages leave reserved queue capacity for alerts.
bool lora_manager_send(const uint8_t payload[LORA_PAYLOAD_LENGTH], bool alert);

#ifdef __cplusplus
}
#endif
