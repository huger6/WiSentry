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

// Start the firmware services in dependency order: transport, Wi-Fi, CSI,
// and traffic generation.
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

    ESP_ERROR_CHECK(telemetry_start(csi_queue, diagnostics_format_stats));
    ESP_ERROR_CHECK(wifi_connection_start(WIFI_CONNECT_TIMEOUT_MS));

    uint8_t bssid[6];                              // Connected access-point BSSID.
    esp_ip4_addr_t gateway;                        // Connected network gateway address.
    ESP_ERROR_CHECK(wifi_connection_get_bssid(bssid));
    ESP_ERROR_CHECK(wifi_connection_get_gateway(&gateway));
    ESP_ERROR_CHECK(csi_capture_start(csi_queue, bssid));
    ESP_ERROR_CHECK(traffic_generator_start(&gateway));

    // FreeRTOS tasks and the Wi-Fi driver keep the application running.
    vTaskDelete(NULL);
}
