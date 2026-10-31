#include <stdlib.h>
#include <string.h>

#include "esp_log.h"
#include "esp_timer.h"
#include "esp_wifi.h"
#include "tasks/csi_capture.h"
#include "tasks/csi_packet.h"
#include "csi_config.h"

static const char *TAG = "csi_capture";
static QueueHandle_t s_csi_queue;

static void csi_receive_callback(void *context, wifi_csi_info_t *data)
{
    (void)context;

    if (data == NULL || data->buf == NULL || data->len == 0 || s_csi_queue == NULL)
    {
        return;
    }

    csi_packet_t packet = {
        // Use the ESP32 monotonic clock at CSI callback time, not the host receive time.
        .timestamp_us = (uint64_t)esp_timer_get_time(),
        .channel = data->rx_ctrl.channel,
        .len = data->len,
        .csi_data = malloc(data->len),
    };

    if (packet.csi_data == NULL)
    {
        return;
    }

    memcpy(packet.csi_data, data->buf, data->len);
    if (xQueueSend(s_csi_queue, &packet, 0) != pdTRUE)
    {
        free(packet.csi_data);
    }
}

esp_err_t csi_capture_start(QueueHandle_t csi_queue)
{
    if (csi_queue == NULL)
    {
        return ESP_ERR_INVALID_ARG;
    }
    s_csi_queue = csi_queue;

    ESP_ERROR_CHECK(esp_wifi_set_promiscuous(true));
    ESP_ERROR_CHECK(esp_wifi_set_channel(CSI_CHANNEL, WIFI_SECOND_CHAN_NONE));
    ESP_ERROR_CHECK(esp_wifi_set_csi_rx_cb(csi_receive_callback, NULL));

    wifi_csi_config_t config = {0};
    config.enable = 1;
    config.acquire_csi_legacy = 1;
    config.acquire_csi_force_lltf = 1;
    config.acquire_csi_ht20 = 1;
    config.acquire_csi_ht40 = 1;
    config.acquire_csi_su = 1;
    config.acquire_csi_mu = 1;
    config.acquire_csi_dcm = 1;
    config.acquire_csi_beamformed = 1;
    config.lltf_bit_mode = 1;

    ESP_ERROR_CHECK(esp_wifi_set_csi_config(&config));
    ESP_ERROR_CHECK(esp_wifi_set_csi(true));
    ESP_LOGI(TAG, "CSI capture started on channel %d", CSI_CHANNEL);
    return ESP_OK;
}
