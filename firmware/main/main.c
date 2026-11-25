#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"
#include "esp_log.h"
#include "nvs_flash.h"
#include "wifi_connection.h"
#include "traffic_generator.h"
#include "diagnostics.h"
#include "tasks/csi_packet.h"
#include "tasks/csi_capture.h"
#include "tasks/telemetry.h"
#include "inference_task.h"
#include "csi_config.h"

static const char *TAG = "main";                  // ESP-IDF log tag for application startup.

// Initialize NVS and recover from an erased or incompatible partition.
static void initialize_nvs(void)
{
    esp_err_t err = nvs_flash_init();              // Result of the latest NVS operation.
    if (err == ESP_ERR_NVS_NO_FREE_PAGES || err == ESP_ERR_NVS_NEW_VERSION_FOUND)
    {
        ESP_ERROR_CHECK(nvs_flash_erase());
        err = nvs_flash_init();
    }
    ESP_ERROR_CHECK(err);
}

// Start the receiver services in dependency order: detector, transport (collector builds),
// Wi-Fi, and CSI.
void app_main(void)
{
    esp_log_level_set("*", ESP_LOG_WARN);
    initialize_nvs();

    QueueHandle_t csi_queue = xQueueCreate(CSI_QUEUE_SIZE, sizeof(uint8_t)); // Queue of slot indices.
    if (csi_queue == NULL)
    {
        ESP_LOGE(TAG, "Failed to create CSI queue");
        ESP_ERROR_CHECK(ESP_ERR_NO_MEM);
    }

#if CONFIG_WISENTRY_USB_COLLECTOR
    // Before telemetry redirects logging into USB frames, so the model check prints as
    // plain text at boot (visible with `idf.py monitor`). Detection stays off without a model.
    ESP_ERROR_CHECK(inference_start(NULL));        // Frames arrive through telemetry.
    ESP_ERROR_CHECK(telemetry_start(csi_queue, diagnostics_format_stats));
#else
    // Production: no USB protocol. The detector drains the capture queue itself.
    ESP_ERROR_CHECK(inference_start(csi_queue));
    if (!inference_enabled())
        ESP_LOGE(TAG, "No usable model package and no USB collector: CSI capture stays off");
#endif
    ESP_ERROR_CHECK(wifi_connection_start(WIFI_CONNECT_TIMEOUT_MS));

    uint8_t bssid[6];                              // Connected access-point BSSID.
    esp_ip4_addr_t gateway;
    ESP_ERROR_CHECK(wifi_connection_get_bssid(bssid));
    ESP_ERROR_CHECK(wifi_connection_get_gateway(&gateway));
#if CONFIG_WISENTRY_USB_COLLECTOR
    ESP_ERROR_CHECK(csi_capture_start(csi_queue, bssid));
    ESP_ERROR_CHECK(traffic_generator_start(&gateway));
    if (inference_enabled())
    {
        // The detector needs CSI all the time, not only during a USB collector session.
        telemetry_set_capture_always_on(true);
        csi_capture_resume();
    }
    telemetry_set_ready(true);
#else
    if (inference_enabled())
    {
        ESP_ERROR_CHECK(csi_capture_start(csi_queue, bssid));
        ESP_ERROR_CHECK(traffic_generator_start(&gateway));
        csi_capture_resume();                      // No sessions: capture runs from now on.
    }
#endif

    // FreeRTOS tasks and the Wi-Fi driver keep the application running.
    vTaskDelete(NULL);
}
