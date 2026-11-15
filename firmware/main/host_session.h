#pragma once
#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"
#include <stdint.h>

void host_session_start(QueueHandle_t command_queue);
uint32_t host_session_dropped_commands(void);
