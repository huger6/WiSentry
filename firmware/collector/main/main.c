#include <string.h>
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
static volatile bool s_network_started;           // CSI capture and pings are running.
static uint8_t s_bssid[6];                        // Access point the capture filters on.
static esp_ip4_addr_t s_gateway;                  // Address the pings go to.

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

// Every successful connection: follow a new access point or gateway (another emitter, or
// the same one after a DHCP change). Runs in the event task.
static void on_link_up(const uint8_t bssid[6], esp_ip4_addr_t gateway)
{
    if (!s_network_started)
        return;
    if (memcmp(bssid, s_bssid, sizeof(s_bssid)) != 0)
    {
        memcpy(s_bssid, bssid, sizeof(s_bssid));
        csi_capture_set_source(bssid);
    }
    if (gateway.addr != s_gateway.addr)
    {
        s_gateway = gateway;
        if (traffic_generator_restart(&gateway) != ESP_OK)
            ESP_LOGE(TAG, "Could not restart the pings towards the new gateway");
    }
}

// Start the receiver services in dependency order: transport, Wi-Fi, and CSI. Capture
// runs only during collector sessions (START to STOP from serial_collector.py).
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

    // The emitter is a 5 GHz-only SoftAP and the dataset is 5 GHz only.
    wifi_connection_set_link_callback(on_link_up);
    ESP_ERROR_CHECK(wifi_connection_start(CONFIG_WIFI_SSID, CONFIG_WIFI_PASSWORD, true));
    while (!wifi_connection_wait(WIFI_CONNECT_TIMEOUT_MS))
        ESP_LOGW(TAG, "Still connecting to %s (last disconnect reason %u)", CONFIG_WIFI_SSID,
                 (unsigned)wifi_connection_last_reason());

    ESP_ERROR_CHECK(wifi_connection_get_bssid(s_bssid));
    ESP_ERROR_CHECK(wifi_connection_get_gateway(&s_gateway));
    ESP_ERROR_CHECK(csi_capture_start(csi_queue, s_bssid));
    ESP_ERROR_CHECK(traffic_generator_start(&s_gateway));
    telemetry_set_ready(true);
    s_network_started = true;

    // FreeRTOS tasks and the Wi-Fi driver keep the application running.
    vTaskDelete(NULL);
}
