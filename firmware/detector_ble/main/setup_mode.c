#include "setup_mode.h"

#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "esp_event.h"
#include "esp_log.h"
#include "esp_netif.h"
#include "esp_system.h"
#include "esp_timer.h"
#include "sdkconfig.h"
#include "ble_link.h"
#include "board.h"
#include "firmware_update.h"
#include "label_code.h"
#include "model_store.h"
#include "setup_service.h"
#include "setup_wifi.h"
#include "uplink.h"
#include "usb_link.h"
#include "wsm_format.h"

static const char *TAG = "setup_mode";        // ESP-IDF log tag for this module.

void setup_mode_button(button_action_t action, bool in_setup)
{
    switch (action) {
    case BUTTON_ACTION_OPEN_SETUP:
        if (!in_setup)
            restart_receiver(SETUP_REASON_BUTTON, 0);
        break;
    case BUTTON_ACTION_PRINT_LABEL:
        label_code_print();
        break;
    case BUTTON_ACTION_FACTORY_RESET:
        uplink_discard_pending();             // The next owner must not get these alerts.
        if (config_store_erase() == ESP_OK)
            restart_receiver(SETUP_REASON_NONE, 0);
        else
            ESP_LOGE(TAG, "factory reset failed");
        break;
    default:
        break;
    }
}

// The model's band, so that setup tests a network the detector can use.
static bool model_needs_5ghz(void)
{
    model_store_model_t model;                // Package that the next boot would run.
    if (model_store_load(&model) != ESP_OK)
        return false;
    bool only_5ghz = model.package.wifi_band == WSM_BAND_5G;
    model_store_release(&model);
    return only_5ghz;
}

void setup_mode_run(const device_config_t *config, setup_reason_t reason)
{
    static const char *const names[] = { "none", "button", "USB", "no Wi-Fi", "not configured" };
    ESP_LOGW(TAG, "setup is open (%s); detection is off", names[reason]);
    ESP_ERROR_CHECK(esp_netif_init());
    ESP_ERROR_CHECK(esp_event_loop_create_default());
    ESP_ERROR_CHECK(setup_wifi_start(model_needs_5ghz()));
    ESP_ERROR_CHECK(label_code_init());       // After Wi-Fi: its radio feeds the random generator.
#ifdef CONFIG_WISENTRY_SETUP_ROOT_CODE
    // Without Wi-Fi, setup opens by itself: the test code then needs someone at the receiver.
    const bool root_code = reason != SETUP_REASON_WIFI_FAILED;
#else
    const bool root_code = false;
#endif
    ESP_ERROR_CHECK(setup_service_start(true, root_code));
    ESP_ERROR_CHECK(usb_link_start());
    esp_err_t err = ble_link_start(label_code_get(), root_code);
    if (err != ESP_OK)
        ESP_LOGE(TAG, "BLE is off (%s); USB still works", esp_err_to_name(err));
    ESP_LOGW(TAG, "free heap %lu bytes, minimum %lu", (unsigned long)esp_get_free_heap_size(),
             (unsigned long)esp_get_minimum_free_heap_size());
    firmware_confirm_after(CONFIG_WISENTRY_CONFIRM_FIRMWARE_S);

    int64_t next_probe_us = esp_timer_get_time() + (int64_t)CONFIG_WISENTRY_SETUP_WIFI_RETRY_S * 1000000;
    for (;;) {
        vTaskDelay(pdMS_TO_TICKS(BOARD_POLL_MS));
        setup_mode_button(board_poll(setup_service_connecting() ? BOARD_LED_FAST : BOARD_LED_SLOW), true);
        // Without a network to join, leaving setup would only bring it back.
        if (setup_service_configured() && !setup_service_connecting() &&
            setup_service_idle_ms() >= CONFIG_WISENTRY_SETUP_IDLE_S * 1000u)
            restart_receiver(SETUP_REASON_NONE, 0);
        if (reason == SETUP_REASON_WIFI_FAILED && config->provisioned && esp_timer_get_time() >= next_probe_us) {
            next_probe_us = esp_timer_get_time() + (int64_t)CONFIG_WISENTRY_SETUP_WIFI_RETRY_S * 1000000;
            setup_service_probe_wifi();
        }
    }
}
