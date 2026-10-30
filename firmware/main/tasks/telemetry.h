#pragma once

#include "esp_err.h"
#include "freertos/queue.h"

esp_err_t telemetry_start(QueueHandle_t csi_queue);
