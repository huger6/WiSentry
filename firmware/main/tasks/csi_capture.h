#pragma once

#include "esp_err.h"
#include "freertos/queue.h"

esp_err_t csi_capture_start(QueueHandle_t csi_queue);
