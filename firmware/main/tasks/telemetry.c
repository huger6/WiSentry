#include <stdio.h>
#include <stdlib.h>

#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "freertos/queue.h"
#include "driver/uart.h"
#include "tasks/csi_packet.h"
#include "tasks/telemetry.h"
#include "csi_config.h"

static void telemetry_task(void *context)
{
    QueueHandle_t csi_queue = (QueueHandle_t)context;
    csi_packet_t packet;

    while (xQueueReceive(csi_queue, &packet, portMAX_DELAY) == pdTRUE)
    {
        // Timestamp is monotonic microseconds since ESP32 boot.
        printf("CSI,%llu,%u", (unsigned long long)packet.timestamp_us,
               (unsigned)packet.channel);
        for (uint16_t i = 0; i < packet.len; ++i)
        {
            printf(",%d", packet.csi_data[i]);
        }
        printf("\n");
        free(packet.csi_data);
    }

    vTaskDelete(NULL);
}

esp_err_t telemetry_start(QueueHandle_t csi_queue)
{
    if (csi_queue == NULL)
    {
        return ESP_ERR_INVALID_ARG;
    }

    esp_err_t err = uart_set_baudrate(UART_NUM_0, TELEMETRY_UART_BAUD_RATE);
    if (err != ESP_OK)
    {
        return err;
    }

    if (xTaskCreate(telemetry_task, "telemetry", TELEMETRY_TASK_STACK_SIZE,
                    csi_queue, TELEMETRY_TASK_PRIORITY, NULL) != pdPASS)
    {
        return ESP_ERR_NO_MEM;
    }

    return ESP_OK;
}
