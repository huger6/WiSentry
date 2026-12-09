// Receiver that records datasets with the fall detector running, without a backend.
//
// It is firmware/detector without the network side: the same capture, model and USB
// collector protocol, but it never contacts the backend and always joins the emitter set in
// menuconfig (CSI capture configuration: WIFI_SSID, WIFI_PASSWORD). The configuration that a
// setup with detector_ble may have left in NVS (Wi-Fi, backend URL and token) is ignored.
// Detected falls are only logged, as the ALARM and SEVERITY lines of the detector task,
// which serial_collector.py writes to the capture's .log during a session.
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
#include "inference_task.h"
#include "wsm_format.h"
#include "csi_config.h"

static const char *TAG = "main";                  // ESP-IDF log tag for application startup.
static volatile bool s_network_started;           // CSI capture and pings are running.
static uint8_t s_bssid[6];                        // Access point the capture filters on.
static esp_ip4_addr_t s_gateway;                  // Address the pings go to.

// Initialize NVS (Wi-Fi driver data, the model store's flag) and recover from an erased or
// incompatible partition.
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

// Every successful connection: follow a new access point or gateway. Runs in the event task.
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

// Start the receiver services in dependency order: detector, transport (collector builds),
// Wi-Fi, and CSI. There is no uplink: uplink_start is never called, so the detector's
// uplink_report_* calls return at once and alarms are never queued, sent or written to NVS
// (the ALARM lines show event=0).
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

    // Plain console text, before telemetry redirects logging into USB frames.
    ESP_LOGW(TAG, "Offline detector: no backend, falls are only logged; joining %s", CONFIG_WIFI_SSID);

#if CONFIG_WISENTRY_USB_COLLECTOR
    // Before telemetry redirects logging, so the model check prints as plain text at boot
    // (visible with `idf.py monitor`). Detection stays off without a model.
    ESP_ERROR_CHECK(inference_start(NULL));        // Frames arrive through telemetry.
    telemetry_set_frame_observer(inference_feed);
    ESP_ERROR_CHECK(telemetry_start(csi_queue, diagnostics_format_stats));
#else
    // No USB protocol: the detector drains the capture queue itself and logs to the console.
    ESP_ERROR_CHECK(inference_start(csi_queue));
    if (!inference_enabled())
        ESP_LOGE(TAG, "No usable model package and no USB collector: CSI capture stays off");
#endif

    inference_status_t inference;                  // The model fixes the Wi-Fi band.
    inference_get_status(&inference);
    wifi_connection_set_link_callback(on_link_up);
    ESP_ERROR_CHECK(wifi_connection_start(CONFIG_WIFI_SSID, CONFIG_WIFI_PASSWORD,
                                          inference.enabled && inference.model_band == WSM_BAND_5G));
    while (!wifi_connection_wait(WIFI_CONNECT_TIMEOUT_MS))
        ESP_LOGW(TAG, "Still connecting to %s (last disconnect reason %u)", CONFIG_WIFI_SSID,
                 (unsigned)wifi_connection_last_reason());

    ESP_ERROR_CHECK(wifi_connection_get_bssid(s_bssid));
    ESP_ERROR_CHECK(wifi_connection_get_gateway(&s_gateway));
#if CONFIG_WISENTRY_USB_COLLECTOR
    ESP_ERROR_CHECK(csi_capture_start(csi_queue, s_bssid));
    ESP_ERROR_CHECK(traffic_generator_start(&s_gateway));
    if (inference_enabled())
    {
        // The detector needs CSI all the time, not only during a USB collector session.
        telemetry_set_capture_always_on(true);
        csi_capture_resume();
    }
    telemetry_set_ready(true);
    s_network_started = true;
#else
    if (inference_enabled())
    {
        ESP_ERROR_CHECK(csi_capture_start(csi_queue, s_bssid));
        ESP_ERROR_CHECK(traffic_generator_start(&s_gateway));
        csi_capture_resume();                      // No sessions: capture runs from now on.
        s_network_started = true;
    }
#endif

    // FreeRTOS tasks and the Wi-Fi driver keep the application running.
    vTaskDelete(NULL);
}
