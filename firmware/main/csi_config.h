#pragma once

// Wi-Fi channel and capture settings for the ESP32-C5 CSI sniffer.
#define CSI_CHANNEL 100
#define CSI_QUEUE_SIZE 50

// UART0 is used by the serial logger.
#define TELEMETRY_UART_BAUD_RATE 921600
#define TELEMETRY_TASK_STACK_SIZE 4096
#define TELEMETRY_TASK_PRIORITY 5
