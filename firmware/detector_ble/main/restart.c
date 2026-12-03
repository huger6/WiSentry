#include "restart.h"

#include <stdbool.h>
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "esp_log.h"
#include "esp_system.h"
#include "nvs.h"
#include "config_store.h"
#include "firmware_update.h"
#include "uplink.h"

#define KEY_SETUP "setup_req"                 // u8: setup_reason_t of the next boot.
#define SAVE_TIMEOUT_MS 3000u                 // Longest wait for the alerts to be saved.

static const char *TAG = "restart";           // ESP-IDF log tag for this module.
static volatile bool s_requested;             // A restart is already on its way.
static setup_reason_t s_reason;               // Reason of that restart.
static uint32_t s_delay_ms;                   // Its delay.

static void store_reason(setup_reason_t reason)
{
    nvs_handle_t handle;                      // Read-write handle.
    if (nvs_open(CONFIG_STORE_NAMESPACE, NVS_READWRITE, &handle) != ESP_OK)
        return;
    if (nvs_set_u8(handle, KEY_SETUP, (uint8_t)reason) == ESP_OK)
        (void)nvs_commit(handle);
    nvs_close(handle);
}

setup_reason_t restart_take_reason(void)
{
    nvs_handle_t handle;                      // Read-only handle.
    uint8_t reason = SETUP_REASON_NONE;       // Stored value.
    if (nvs_open(CONFIG_STORE_NAMESPACE, NVS_READONLY, &handle) != ESP_OK)
        return SETUP_REASON_NONE;
    (void)nvs_get_u8(handle, KEY_SETUP, &reason);
    nvs_close(handle);
    if (reason != SETUP_REASON_NONE)
        store_reason(SETUP_REASON_NONE);      // Valid for one boot: a crash in setup ends it.
    return reason <= SETUP_REASON_UNCONFIGURED ? (setup_reason_t)reason : SETUP_REASON_NONE;
}

static void restart_task(void *argument)
{
    (void)argument;
    vTaskDelay(pdMS_TO_TICKS(s_delay_ms));
    uplink_save_pending(SAVE_TIMEOUT_MS);
    firmware_confirm();                       // A planned restart is not a failed firmware.
    if (s_reason != SETUP_REASON_NONE)
        store_reason(s_reason);
    esp_restart();
}

void restart_receiver(setup_reason_t reason, uint32_t delay_ms)
{
    if (s_requested)
        return;
    s_requested = true;
    s_reason = reason;
    s_delay_ms = delay_ms;
    ESP_LOGW(TAG, "restarting%s", reason == SETUP_REASON_NONE ? "" : " into setup");
    if (xTaskCreate(restart_task, "restart", 4096, NULL, 5, NULL) != pdPASS)
        esp_restart();                        // No memory for a tidy restart.
}
