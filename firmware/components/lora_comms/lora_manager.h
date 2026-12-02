#pragma once

#include <stdbool.h>
#include <stdint.h>
#include "esp_err.h"
#include "lora_payload.h"

#ifdef __cplusplus
extern "C" {
#endif

esp_err_t lora_manager_start(void);
bool lora_manager_enqueue_fall(uint8_t room_id, uint8_t confidence_percent);

#ifdef __cplusplus
}
#endif
