#pragma once

#include "esp_err.h"
#include "freertos/queue.h"
#include <stddef.h>
#include <stdint.h>

// Callback used to fill the fourteen 32-bit fields of a STAT payload.
typedef void (*telemetry_stats_formatter_t)(uint32_t fields[14], uint32_t tx_drops);

// Install USB Serial/JTAG transport and start the CSI telemetry task.
esp_err_t telemetry_start(QueueHandle_t csi_queue,
                          telemetry_stats_formatter_t stats_formatter); // Queue and optional STAT callback.
