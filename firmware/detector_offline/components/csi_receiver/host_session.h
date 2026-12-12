#pragma once
#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"
#include <stdint.h>

typedef struct {
    uint32_t rx_bytes;
    uint32_t frames_ok;
    uint32_t crc_errors;
    uint32_t version_errors;
    uint32_t cmd_dropped;
} host_session_diagnostics_t;

void host_session_start(QueueHandle_t command_queue);
host_session_diagnostics_t host_session_get_diagnostics(void);
