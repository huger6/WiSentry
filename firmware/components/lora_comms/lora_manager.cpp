#include "lora_manager.h"

#include <cstring>
#include <inttypes.h>
#include <RadioLib.h>
#include "sdkconfig.h"
#include "driver/spi_common.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"
#include "freertos/task.h"
#include "nvs.h"
#include "lora_config.h"

static const char *TAG = "lora"; // RadioLib / LoRaWAN diagnostics.

typedef struct {
    uint8_t payload[LORA_PAYLOAD_LENGTH]; // Application bytes, identical for all fall retries.
    lora_event_type_t event_type;         // Heartbeats are not retransmitted.
} lora_queue_item_t;

static EspHal s_hal(LORA_SX1276_SCK_GPIO, LORA_SX1276_MISO_GPIO, LORA_SX1276_MOSI_GPIO,
                    SPI2_HOST, 2000000);
static Module s_module(&s_hal, LORA_SX1276_NSS_GPIO, LORA_SX1276_DIO0_GPIO,
                       LORA_SX1276_RESET_GPIO, RADIOLIB_NC);
static SX1276 s_radio(&s_module);
static LoRaWANNode s_node(&s_radio, &EU868);
static QueueHandle_t FallAlertQueue;
static bool s_started;
static bool s_persistence_write_failed;
static const uint8_t s_nwk_skey[16] = LORA_ABP_NWKSKEY;
static const uint8_t s_app_skey[16] = LORA_ABP_APPSKEY;

static void store_buffer(const char *key, uint8_t *buffer, size_t length)
{
    nvs_handle_t handle;
    esp_err_t err = nvs_open(LORA_NVS_NAMESPACE, NVS_READWRITE, &handle);
    if (err == ESP_OK) {
        err = nvs_set_blob(handle, key, buffer, length);
        if (err == ESP_OK)
            err = nvs_commit(handle);
        nvs_close(handle);
    }
    if (err != ESP_OK) {
        s_persistence_write_failed = true;
        ESP_LOGE(TAG, "NVS save failed for %s: %s", key, esp_err_to_name(err));
    }
}

static void restore_buffer(const char *key, uint8_t *buffer, size_t length)
{
    nvs_handle_t handle;
    esp_err_t err = nvs_open(LORA_NVS_NAMESPACE, NVS_READONLY, &handle);
    if (err == ESP_ERR_NVS_NOT_FOUND)
        return;
    if (err != ESP_OK) {
        ESP_LOGE(TAG, "NVS open failed while restoring %s: %s", key, esp_err_to_name(err));
        return;
    }

    size_t stored_length = length;
    err = nvs_get_blob(handle, key, buffer, &stored_length);
    nvs_close(handle);
    if (err == ESP_ERR_NVS_NOT_FOUND)
        return;
    if (err != ESP_OK || stored_length != length) {
        ESP_LOGE(TAG, "NVS restore failed for %s (status=%s, length=%u, expected=%u)",
                 key, esp_err_to_name(err), (unsigned)stored_length, (unsigned)length);
    }
}

static void store_persistence(uint8_t *buffer, size_t length)
{
    store_buffer("persist", buffer, length);
}

static void restore_persistence(uint8_t *buffer, size_t length)
{
    restore_buffer("persist", buffer, length);
}

static void store_session(uint8_t *buffer, size_t length)
{
    store_buffer("session", buffer, length);
}

static void restore_session(uint8_t *buffer, size_t length)
{
    restore_buffer("session", buffer, length);
}

static bool queue_item(uint8_t room_id, lora_event_type_t event_type, uint8_t confidence_percent)
{
    if (FallAlertQueue == nullptr)
        return false;

    lora_queue_item_t item = {}; // Queue copy; no heap allocation on the inference task.
    item.event_type = event_type;
    lora_payload_encode(room_id, event_type, confidence_percent, item.payload);
    if (xQueueSend(FallAlertQueue, &item, 0) != pdTRUE) {
        ESP_LOGW(TAG, "alert queue full; dropping event=%u", (unsigned)event_type);
        return false;
    }
    return true;
}

static void wait_until_uplink_allowed(void)
{
    for (;;) {
        RadioLibTime_t wait_ms = s_node.timeUntilUplink();
        if (wait_ms <= 0)
            return;
        const TickType_t delay_ticks = pdMS_TO_TICKS(wait_ms > 1000 ? 1000 : wait_ms);
        vTaskDelay(delay_ticks > 0 ? delay_ticks : 1);
    }
}

static int16_t transmit(const lora_queue_item_t *item, unsigned attempt)
{
    wait_until_uplink_allowed();
    LoRaWANEvent_t event = {};
    s_persistence_write_failed = false;
    ESP_LOGI(TAG, "EV_TXSTART attempt=%u/%u payload=%02X %02X %02X",
             attempt, item->event_type == LORA_EVENT_FALL ? LORA_FALL_TRANSMISSIONS : 1,
             item->payload[0], item->payload[1], item->payload[2]);
    int16_t status = s_node.sendReceive(item->payload, sizeof(item->payload),
                                        LORA_APP_FPORT, false, &event, nullptr);
    ESP_LOGI(TAG, "EV_TXCOMPLETE status=%d fCnt=%" PRIu32 " freq=%" PRIu32 " Hz",
             status, event.fCnt, event.freq);
    if (s_persistence_write_failed)
        ESP_LOGE(TAG, "LoRaWAN counters may not survive reboot; inspect NVS errors above");
    return status;
}

static void lora_tx_task(void *argument)
{
    (void)argument;
    lora_queue_item_t item = {}; // One item dequeued at a time.
    int64_t last_fall_us = 0;
    for (;;) {
        if (xQueueReceive(FallAlertQueue, &item, portMAX_DELAY) != pdTRUE)
            continue;

        const int64_t now_us = esp_timer_get_time();
        if (item.event_type == LORA_EVENT_FALL && last_fall_us != 0 &&
            now_us - last_fall_us < (int64_t)LORA_EVENT_COOLDOWN_MS * 1000) {
            ESP_LOGW(TAG, "fall suppressed by %u ms event cooldown", LORA_EVENT_COOLDOWN_MS);
            continue;
        }

        const unsigned transmissions = item.event_type == LORA_EVENT_FALL ? LORA_FALL_TRANSMISSIONS : 1;
        if (item.event_type == LORA_EVENT_FALL)
            last_fall_us = now_us;
        for (unsigned attempt = 1; attempt <= transmissions; ++attempt) {
            (void)transmit(&item, attempt);
            if (attempt < transmissions)
                vTaskDelay(pdMS_TO_TICKS(LORA_FALL_RETRY_INTERVAL_MS));
        }
    }
}

#if CONFIG_TEST_LORA_STANDALONE
static void lora_test_producer_task(void *argument)
{
    (void)argument;
    (void)queue_item(0x01, LORA_EVENT_HEARTBEAT, 100);
    for (;;) {
        vTaskDelay(pdMS_TO_TICKS(LORA_STANDALONE_FALL_INTERVAL_MS));
        (void)queue_item(0x01, LORA_EVENT_FALL, 0x5F);
    }
}
#endif

esp_err_t lora_manager_start(void)
{
    if (s_started)
        return ESP_OK;
#if !LORA_ABP_CREDENTIALS_CONFIGURED
    ESP_LOGE(TAG, "ABP credentials are not configured; copy lora_secrets.h.example to lora_secrets.h");
    return ESP_ERR_INVALID_STATE;
#endif

    ESP_LOGI(TAG, "SPI2 pins SCK=%d MISO=%d MOSI=%d CS=%d DIO0=%d RST=%d DIO1=unused",
             LORA_SX1276_SCK_GPIO, LORA_SX1276_MISO_GPIO, LORA_SX1276_MOSI_GPIO,
             LORA_SX1276_NSS_GPIO, LORA_SX1276_DIO0_GPIO, LORA_SX1276_RESET_GPIO);
    ConfigLoRa_t radio_config;
    radio_config.frequency = LORA_EU868_CHANNEL_0_HZ;
    int16_t status = s_radio.begin(radio_config);
    if (status != RADIOLIB_ERR_NONE) {
        ESP_LOGE(TAG, "SX1276/SPI initialization failed: %d", status);
        return ESP_FAIL;
    }

    s_node.setCallbackStorePersistence(store_persistence);
    s_node.setCallbackRestorePersistence(restore_persistence);
    s_node.setCallbackStoreSession(store_session);
    s_node.setCallbackRestoreSession(restore_session);

    status = s_node.beginABP(LORA_ABP_DEVADDR, nullptr, nullptr, s_nwk_skey, s_app_skey);
    if (status < RADIOLIB_ERR_NONE) {
        ESP_LOGE(TAG, "ABP configuration failed: %d", status);
        return ESP_FAIL;
    }
    status = s_node.loadBuffers();
    if (status < RADIOLIB_ERR_NONE) {
        ESP_LOGE(TAG, "LoRaWAN NVS restore failed: %d", status);
        return ESP_FAIL;
    }
    status = s_node.activateABP();
    if (status < RADIOLIB_ERR_NONE) {
        ESP_LOGE(TAG, "ABP activation failed: %d", status);
        return ESP_FAIL;
    }
    ESP_LOGI(TAG, "ABP ready on EU868; activation status=%d", status);

    FallAlertQueue = xQueueCreate(LORA_QUEUE_LENGTH, sizeof(lora_queue_item_t));
    if (FallAlertQueue == nullptr) {
        ESP_LOGE(TAG, "could not create FallAlertQueue");
        return ESP_ERR_NO_MEM;
    }
    if (xTaskCreate(lora_tx_task, "lora_tx", CONFIG_WISENTRY_LORA_TASK_STACK_SIZE,
                    nullptr, CONFIG_WISENTRY_LORA_TASK_PRIORITY, nullptr) != pdPASS) {
        vQueueDelete(FallAlertQueue);
        FallAlertQueue = nullptr;
        ESP_LOGE(TAG, "could not create LoRa transmission task");
        return ESP_ERR_NO_MEM;
    }
    s_started = true;

#if CONFIG_TEST_LORA_STANDALONE
    if (xTaskCreate(lora_test_producer_task, "lora_test", 3072, nullptr,
                    CONFIG_WISENTRY_LORA_TASK_PRIORITY, nullptr) != pdPASS) {
        ESP_LOGE(TAG, "could not create standalone LoRa test task");
        return ESP_ERR_NO_MEM;
    }
#endif
    return ESP_OK;
}

bool lora_manager_enqueue_fall(uint8_t room_id, uint8_t confidence_percent)
{
    return queue_item(room_id, LORA_EVENT_FALL, confidence_percent);
}
