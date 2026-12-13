#include <string.h>
#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"
#include "freertos/task.h"
#include "esp_bt.h"
#include "esp_log.h"
#include "esp_timer.h"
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
#include "uplink.h"
#include "csi_config.h"
#include "board.h"
#include "firmware_update.h"
#include "label_code.h"
#include "restart.h"
#include "setup_mode.h"
#include "setup_service.h"
#include "usb_link.h"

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

// Every successful connection: follow a new access point or gateway, then let the uplink
// send a heartbeat and retry waiting messages. Runs in the event task.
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
    uplink_notify_link_up();
}

// Watch the BOOT button, blink the LED while Wi-Fi connects, and open setup when the stored
// network keeps failing.
static void supervisor_task(void *argument)
{
    (void)argument;
    int64_t offline_since = esp_timer_get_time();  // Last moment with Wi-Fi.
    for (;;)
    {
        vTaskDelay(pdMS_TO_TICKS(BOARD_POLL_MS));
        bool connected = wifi_connection_is_connected();
        setup_mode_button(board_poll(connected ? BOARD_LED_OFF : BOARD_LED_FAST), false);
        int64_t now = esp_timer_get_time();
        if (connected)
            offline_since = now;
        else if (s_config.provisioned && now - offline_since >= (int64_t)CONFIG_WISENTRY_SETUP_WIFI_FAIL_S * 1000000)
            restart_receiver(SETUP_REASON_WIFI_FAILED, 0);
    }
}

// Start the receiver services in dependency order: configuration, detector, transport,
// uplink, Wi-Fi, and CSI.
static void run_detector(void)
{
    // BLE never runs in this boot: give its memory to the detector and to TLS.
    if (esp_bt_mem_release(ESP_BT_MODE_BLE) != ESP_OK)
        ESP_LOGW(TAG, "Could not release the Bluetooth memory");

    QueueHandle_t csi_queue = xQueueCreate(CSI_QUEUE_SIZE, sizeof(uint8_t)); // Queue of slot indices.
    if (csi_queue == NULL)
    {
        ESP_LOGE(TAG, "Failed to create CSI queue");
        ESP_ERROR_CHECK(ESP_ERR_NO_MEM);
    }
    ESP_ERROR_CHECK(setup_service_start(false, false));   // Before USB, which hands it requests.
#if CONFIG_WISENTRY_USB_COLLECTOR
    // Before telemetry redirects logging into USB frames, so the model check prints as
    // plain text at boot (visible with `idf.py monitor`). Detection stays off without a model.
    ESP_ERROR_CHECK(inference_start(NULL));        // Frames arrive through telemetry.
    telemetry_set_frame_observer(inference_feed);
    telemetry_set_provision_handler(setup_service_handle_usb);
    ESP_ERROR_CHECK(telemetry_start(csi_queue, diagnostics_format_stats));
#else
    // Production: no collector protocol. The detector drains the capture queue itself.
    ESP_ERROR_CHECK(inference_start(csi_queue));
    if (!inference_enabled())
        ESP_LOGE(TAG, "No usable model package and no USB collector: CSI capture stays off");
    ESP_ERROR_CHECK(usb_link_start());
#endif
    ESP_ERROR_CHECK(uplink_start(&s_config));
    if (xTaskCreate(supervisor_task, "supervisor", 4096, NULL, 4, NULL) != pdPASS)
        ESP_ERROR_CHECK(ESP_ERR_NO_MEM);

    inference_status_t inference;                  // The model fixes the Wi-Fi band.
    inference_get_status(&inference);
    wifi_connection_set_link_callback(on_link_up);
    ESP_ERROR_CHECK(wifi_connection_start(s_config.wifi_ssid, s_config.wifi_password,
                                          inference.enabled && inference.model_band == WSM_BAND_5G));
    if (label_code_init() != ESP_OK)               // After Wi-Fi: its radio feeds the random generator.
        ESP_LOGE(TAG, "Could not load the label code");
    firmware_confirm_after(CONFIG_WISENTRY_CONFIRM_FIRMWARE_S);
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
}

void app_main(void)
{
    esp_log_level_set("*", ESP_LOG_WARN);
    initialize_nvs();
    ESP_ERROR_CHECK(config_store_init());
    ESP_ERROR_CHECK(config_store_load(&s_config));
    ESP_ERROR_CHECK(board_init());

    setup_reason_t reason = restart_take_reason(); // Why this boot opens setup, if it does.
    if (reason == SETUP_REASON_NONE && !config_valid_ssid(s_config.wifi_ssid))
        reason = SETUP_REASON_UNCONFIGURED;
    if (reason != SETUP_REASON_NONE)
        setup_mode_run(&s_config, reason);         // Ends with a restart.
    run_detector();

    // FreeRTOS tasks and the Wi-Fi driver keep the application running.
    vTaskDelete(NULL);
}
