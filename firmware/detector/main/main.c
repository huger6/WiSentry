#include <string.h>
#include "sdkconfig.h"
#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"
#include "freertos/task.h"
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
#include "config_store.h"
#include "alert_transport.h"
#include "csi_config.h"
#if CONFIG_WISENTRY_LORA_STANDALONE_TEST
#include "lora_manager.h"
#endif

static const char *TAG = "main";                  // ESP-IDF log tag for application startup.
static device_config_t s_config;                  // Provisioned (or development) configuration.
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

// Every successful connection: follow a new access point or gateway, then tell the alert
// transport (the uplink sends a heartbeat and retries waiting messages). Runs in the event task.
static void on_link_up(const uint8_t bssid[6], esp_ip4_addr_t gateway)
{
    if (s_network_started)
    {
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
    alert_notify_link_up();
}

#if CONFIG_WISENTRY_LORA_STANDALONE_TEST
#define LORA_TEST_ASSESSED_DELAY_MS 20000         // The severity follows an alarm about 20 s later.
#define LORA_TEST_CONFIDENCE_PERCENT 95           // Simulated alarm probability.

// The LoRa path alone: a heartbeat at boot, then a simulated fall (detected, then assessed)
// every WISENTRY_LORA_STANDALONE_INTERVAL_S. Never returns.
static void run_lora_standalone_test(void)
{
    esp_log_level_set("lora", ESP_LOG_INFO);
    ESP_LOGW(TAG, "WISENTRY_LORA_STANDALONE_TEST: Wi-Fi, CSI, detector and backend are off");
    ESP_ERROR_CHECK(lora_manager_start());
    uint8_t payload[LORA_PAYLOAD_LENGTH];         // Encoded message.
    lora_payload_heartbeat(CONFIG_WISENTRY_LORA_ROOM_ID, 0, 0, LORA_HEARTBEAT_BOOT, payload);
    if (!lora_manager_send(payload, false))
        ESP_LOGE(TAG, "Boot heartbeat not queued");
    for (uint8_t sequence = 1;; ++sequence)       // Simulated fall number (wraps at 256).
    {
        vTaskDelay(pdMS_TO_TICKS(CONFIG_WISENTRY_LORA_STANDALONE_INTERVAL_S * 1000));
        ESP_LOGW(TAG, "Simulated fall %u", (unsigned)sequence);
        lora_payload_detected(CONFIG_WISENTRY_LORA_ROOM_ID, sequence, LORA_TEST_CONFIDENCE_PERCENT, payload);
        if (!lora_manager_send(payload, true))
            ESP_LOGE(TAG, "Simulated fall %u not queued", (unsigned)sequence);
        vTaskDelay(pdMS_TO_TICKS(LORA_TEST_ASSESSED_DELAY_MS));
        lora_payload_assessed(CONFIG_WISENTRY_LORA_ROOM_ID, sequence, LORA_TEST_CONFIDENCE_PERCENT,
                              LORA_SEVERITY_NO_RECOVERY, payload);
        if (!lora_manager_send(payload, true))
            ESP_LOGE(TAG, "Severity of simulated fall %u not queued", (unsigned)sequence);
    }
}
#endif

// Start the receiver services in dependency order: configuration, detector, transport
// (collector builds), alert transport, Wi-Fi, and CSI.
void app_main(void)
{
    esp_log_level_set("*", ESP_LOG_WARN);
    initialize_nvs();
#if CONFIG_WISENTRY_LORA_STANDALONE_TEST
    run_lora_standalone_test();
#endif
    ESP_ERROR_CHECK(config_store_init());
    ESP_ERROR_CHECK(config_store_load(&s_config));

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
    telemetry_set_frame_observer(inference_feed);
    ESP_ERROR_CHECK(telemetry_start(csi_queue, diagnostics_format_stats));
#else
    // Production: no USB protocol. The detector drains the capture queue itself.
    ESP_ERROR_CHECK(inference_start(csi_queue));
    if (!inference_enabled())
        ESP_LOGE(TAG, "No usable model package and no USB collector: CSI capture stays off");
#endif
    ESP_ERROR_CHECK(alert_transport_start(&s_config));

    inference_status_t inference;                  // The model fixes the Wi-Fi band.
    inference_get_status(&inference);
    wifi_connection_set_link_callback(on_link_up);
    ESP_ERROR_CHECK(wifi_connection_start(s_config.wifi_ssid, s_config.wifi_password,
                                          inference.enabled && inference.model_band == WSM_BAND_5G));
    while (!wifi_connection_wait(WIFI_CONNECT_TIMEOUT_MS))
        ESP_LOGW(TAG, "Still connecting to %s (last disconnect reason %u)", s_config.wifi_ssid,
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
