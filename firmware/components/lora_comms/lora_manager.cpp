#include "lora_manager.h"

#include <cinttypes>
#include <cstring>
#include <RadioLib.h>
#include "sdkconfig.h"
#include "driver/gpio.h"
#include "driver/spi_common.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "wifi_connection.h"
#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"
#include "freertos/task.h"
#include "nvs.h"
#include "lora_config.h"

static const char *TAG = "lora"; // ESP-IDF log tag for the radio and the LoRaWAN session.

// RadioLib's ESP-IDF HAL with a cooperative yield(). The LoRaWAN stack waits for TxDone, for
// the RX windows to open and for them to close in spin loops that call yield() (no sleep
// callback is set). EspHal's taskYIELD() only lets tasks of the same or higher priority run,
// so on the single-core ESP32-C5 the idle task would starve for seconds per uplink. Sleeping
// one tick instead makes those waits up to 10 ms late, which LORA_RX_SCAN_GUARD_MS absorbs.
// The other RadioLib loops that call yield() (blocking transmit/receive, SX126x BUSY waits,
// the microsecond waits of RTTY and similar protocols) are not used here.
class CooperativeEspHal : public EspHal {
public:
    CooperativeEspHal(int8_t sck, int8_t miso, int8_t mosi, spi_host_device_t host, uint32_t clock_hz)
        : EspHal(sck, miso, mosi, host, clock_hz) {}

    void yield() override { vTaskDelay(1); }
};

typedef struct {
    uint8_t payload[LORA_PAYLOAD_LENGTH]; // Application bytes (lora_payload.h).
    bool alert;                           // Fall message, allowed into the reserved slots.
} lora_queue_item_t;

static CooperativeEspHal s_hal(LORA_SX1276_SCK_GPIO, LORA_SX1276_MISO_GPIO, LORA_SX1276_MOSI_GPIO,
                               SPI2_HOST, LORA_SPI_CLOCK_HZ); // SPI2 bus and GPIO access.
static Module s_module(&s_hal, LORA_SX1276_NSS_GPIO, LORA_SX1276_DIO0_GPIO,
                       LORA_SX1276_RESET_GPIO, RADIOLIB_NC); // DIO0 is the IRQ; DIO1 is not wired.
static SX1276 s_radio(&s_module);                 // The LoRa Bee's transceiver.
// RadioLib keeps the enabled-channel bitmaps protected. Each uplink already takes its channel
// out of channelFlags until every channel was used; skip_channel also keeps a fall copy off the
// channel of the uplink just before it when that cycle starts again.
class WiSentryNode : public LoRaWANNode {
public:
    using LoRaWANNode::LoRaWANNode;

    // Make every enabled channel available for the next uplink except `index`.
    void skip_channel(uint32_t index)
    {
        memcpy(channelFlags, channelMasks, sizeof(channelFlags));
        channelFlags[index / 16] &= (uint16_t)~(1u << (index % 16));
    }
};
static WiSentryNode s_node(&s_radio, &EU868);     // Class A node on the EU868 band plan.
static QueueHandle_t s_fall_alert_queue;           // Isolated low-priority LoRa uplink work queue.
static volatile bool s_ready;                     // The radio and the ABP session are up.
static bool s_persistence_write_failed;           // An NVS write failed during the current operation.
static int64_t s_last_alert_queued_us;              // Cooldown between distinct fall notifications.
static uint32_t s_last_channel_index = UINT32_MAX;  // Previous EU868 default channel (868.1/3/5 MHz).
static const uint8_t s_nwk_skey[16] = LORA_ABP_NWKSKEY; // NwkSKey, MSB first (LoRaWAN 1.0.x).
static const uint8_t s_app_skey[16] = LORA_ABP_APPSKEY; // AppSKey, MSB first.

static void store_buffer(const char *key, uint8_t *buffer, size_t length)
{
    nvs_handle_t handle;                          // Open NVS namespace.
    esp_err_t err = nvs_open(LORA_NVS_NAMESPACE, NVS_READWRITE, &handle); // Result of the latest NVS call.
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

// RadioLib hands over an uninitialized stack buffer. Without a valid saved copy it gets
// zeros, which RadioLib rejects as RADIOLIB_ERR_CHECKSUM_MISMATCH before starting a new
// session.
static void restore_buffer(const char *key, uint8_t *buffer, size_t length)
{
    memset(buffer, 0, length);
    nvs_handle_t handle;                          // Open NVS namespace.
    esp_err_t err = nvs_open(LORA_NVS_NAMESPACE, NVS_READONLY, &handle); // Result of the latest NVS call.
    if (err == ESP_ERR_NVS_NOT_FOUND)
        return;
    if (err != ESP_OK) {
        ESP_LOGW(TAG, "NVS open failed while restoring %s: %s", key, esp_err_to_name(err));
        return;
    }
    size_t stored_length = length;                // In: buffer size; out: blob size.
    err = nvs_get_blob(handle, key, buffer, &stored_length);
    nvs_close(handle);
    if (err == ESP_ERR_NVS_NOT_FOUND)
        return;
    if (err != ESP_OK || stored_length != length) {
        ESP_LOGW(TAG, "Saved %s ignored (%s, %u of %u bytes)", key, esp_err_to_name(err),
                 (unsigned)stored_length, (unsigned)length);
        memset(buffer, 0, length);
    }
}

static void store_persistence(uint8_t *buffer, size_t length) { store_buffer("persist", buffer, length); }
static void restore_persistence(uint8_t *buffer, size_t length) { restore_buffer("persist", buffer, length); }
static void store_session(uint8_t *buffer, size_t length) { store_buffer("session", buffer, length); }
static void restore_session(uint8_t *buffer, size_t length) { restore_buffer("session", buffer, length); }

// Bring up the SX1276 and the ABP session. Safe to call again after a failure.
static bool start_session(void)
{
    // RadioLib's DIO0 handler is in IRAM only when ESP32 is defined (LoRaWAN.cpp), which plain
    // ESP-IDF does not do, and EspHal installs the GPIO ISR service with ESP_INTR_FLAG_IRAM. An
    // IRAM service would call that flash-resident handler while an NVS write has the flash
    // cache off. Install the service first without the flag; EspHal accepts the existing one.
    esp_err_t err = gpio_install_isr_service(0);  // Result of the ISR service installation.
    if (err != ESP_OK && err != ESP_ERR_INVALID_STATE) {
        ESP_LOGE(TAG, "GPIO ISR service: %s", esp_err_to_name(err));
        return false;
    }

    ConfigLoRa_t radio_config;                    // RadioLib defaults; LoRaWAN sets each uplink's parameters.
    radio_config.frequency = LORA_EU868_CHANNEL_0_HZ;
    int16_t status = s_radio.begin(radio_config); // RadioLib status code.
    if (status != RADIOLIB_ERR_NONE) {
        ESP_LOGE(TAG, "SX1276 start failed: %d%s", status,
                 status == RADIOLIB_ERR_CHIP_NOT_FOUND ? " (no answer on SPI: check wiring and 3V3)" : "");
        return false;
    }

    s_node.setCallbackStorePersistence(store_persistence);
    s_node.setCallbackRestorePersistence(restore_persistence);
    s_node.setCallbackStoreSession(store_session);
    s_node.setCallbackRestoreSession(restore_session);
    status = s_node.beginABP(LORA_ABP_DEVADDR, nullptr, nullptr, s_nwk_skey, s_app_skey);
    if (status != RADIOLIB_ERR_NONE) {
        ESP_LOGE(TAG, "ABP configuration failed: %d", status);
        return false;
    }

    // No saved session (first boot), a corrupt one or one made with other keys is normal:
    // activateABP then starts a new session with frame counter 0.
    status = s_node.loadBuffers();
    if (status != RADIOLIB_ERR_NONE)
        ESP_LOGW(TAG, "No usable saved session (%d): starting a new one", status);

    // Both successful results are negative codes.
    status = s_node.activateABP();
    if (status == RADIOLIB_LORAWAN_NEW_SESSION) {
        ESP_LOGW(TAG, "New ABP session: the frame counter starts at 0 (if TTN drops the uplinks, "
                      "reset the device's frame counters there)");
    } else if (status == RADIOLIB_LORAWAN_SESSION_RESTORED) {
        ESP_LOGI(TAG, "ABP session restored from NVS");
    } else {
        ESP_LOGE(TAG, "ABP activation failed: %d", status);
        return false;
    }

    // After activation: creating or restoring a session resets the duty cycle to the band's.
    s_node.setADR(false);                         // Fixed data rate, so the airtime stays predictable.
    s_node.setDutyCycle(true, CONFIG_WISENTRY_LORA_DUTY_CYCLE_MS_PER_HOUR);
    s_node.scanGuardA = LORA_RX_SCAN_GUARD_MS;
    status = s_node.setDatarate(CONFIG_WISENTRY_LORA_DATARATE);
    if (status != RADIOLIB_ERR_NONE) {
        ESP_LOGE(TAG, "Data rate DR%d rejected: %d", CONFIG_WISENTRY_LORA_DATARATE, status);
        return false;
    }
    ESP_LOGI(TAG, "Ready: EU868 DR%d, ADR off, airtime budget %d ms/h, DevAddr %08" PRIX32,
             CONFIG_WISENTRY_LORA_DATARATE, CONFIG_WISENTRY_LORA_DUTY_CYCLE_MS_PER_HOUR,
             (uint32_t)LORA_ABP_DEVADDR);
    return true;
}

// Sleep until the duty-cycle budget allows the next uplink (sendReceive refuses it otherwise).
static bool wait_until_uplink_allowed(void)
{
    RadioLibTime_t wait_ms = s_node.timeUntilUplink(); // 0 once an uplink is allowed.
    if (wait_ms > 0)
        ESP_LOGI(TAG, "Duty cycle: next uplink in %lu ms", (unsigned long)wait_ms);
    while (wait_ms > 0) {
        if (wifi_connection_is_connected())
            return false;
        TickType_t ticks = pdMS_TO_TICKS(wait_ms > LORA_WAIT_STEP_MS ? LORA_WAIT_STEP_MS : wait_ms); // Sleep step.
        vTaskDelay(ticks > 0 ? ticks : 1);
        wait_ms = s_node.timeUntilUplink();
    }
    return !wifi_connection_is_connected();
}

static bool transmit_once(const lora_queue_item_t *item)
{
    const uint8_t *p = item->payload;             // Shorthand for the log lines.
    if (wifi_connection_is_connected() || !wait_until_uplink_allowed()) {
        ESP_LOGI(TAG, "Queued uplink dropped: Wi-Fi is connected");
        return false;
    }
    // RadioLib chooses randomly among enabled channels. For retries, mask out the previous
    // default channel so consecutive copies rotate through 868.1, 868.3 and 868.5 MHz.
    if (item->alert && s_last_channel_index < 3)
        s_node.skip_channel(s_last_channel_index);
    LoRaWANEvent_t event = {};                    // Uplink details; filled only once the frame left the radio.
    event.dir = 0xFF;
    s_persistence_write_failed = false;
    int16_t status = s_node.sendReceive(item->payload, LORA_PAYLOAD_LENGTH, LORA_PAYLOAD_FPORT,
                                        false, &event, nullptr); // 0, RX window of a downlink, or error.
    if (event.dir != RADIOLIB_LORAWAN_UPLINK) {
        ESP_LOGE(TAG, "Uplink failed (%d), payload %02X %02X %02X dropped", status, p[0], p[1], p[2]);
        return false;
    } else {
        ESP_LOGI(TAG, "Uplink fCnt=%" PRIu32 " DR%u %" PRIu32 " Hz %d dBm payload %02X %02X %02X",
                 event.fCnt, (unsigned)event.datarate, event.freq, event.power, p[0], p[1], p[2]);
        if (event.freq == 868100000UL) s_last_channel_index = 0;
        else if (event.freq == 868300000UL) s_last_channel_index = 1;
        else if (event.freq == 868500000UL) s_last_channel_index = 2;
        if (status > 0)
            ESP_LOGI(TAG, "Downlink received in RX%d", status);
        else if (status < 0)
            ESP_LOGW(TAG, "RX windows after fCnt=%" PRIu32 " failed (%d); the uplink itself was sent",
                     event.fCnt, status);
    }
    if (s_persistence_write_failed)
        ESP_LOGE(TAG, "Frame counters may not survive a reboot: see the NVS errors above");
    return true;
}

static void transmit(const lora_queue_item_t *item)
{
    const uint8_t copies = item->alert ? LORA_FALL_TX_COPIES : 1;
    for (uint8_t copy = 0; copy < copies; ++copy) {
        if (wifi_connection_is_connected()) {
            ESP_LOGI(TAG, "Remaining fall backup copies canceled: Wi-Fi reconnected");
            break;
        }
        if (copy > 0)
            vTaskDelay(pdMS_TO_TICKS(LORA_FALL_REPEAT_INTERVAL_MS));
        ESP_LOGI(TAG, "%s uplink copy %u/%u", item->alert ? "Fall" : "Routine",
                 (unsigned)(copy + 1), (unsigned)copies);
        (void)transmit_once(item);
    }
}

static void lora_task(void *argument)
{
    (void)argument;
    while (!start_session()) {
        ESP_LOGW(TAG, "Retrying in %d s", LORA_INIT_RETRY_MS / 1000);
        vTaskDelay(pdMS_TO_TICKS(LORA_INIT_RETRY_MS));
    }
    s_ready = true;
    lora_queue_item_t item;                       // One payload at a time.
    for (;;) {
        if (xQueueReceive(s_fall_alert_queue, &item, portMAX_DELAY) == pdTRUE)
            transmit(&item);
    }
}

esp_err_t lora_manager_start(void)
{
    if (s_fall_alert_queue != nullptr)
        return ESP_OK;
#if !LORA_ABP_CREDENTIALS_CONFIGURED
    ESP_LOGE(TAG, "ABP credentials are not configured: copy lora_secrets.h.example to lora_secrets.h");
    return ESP_ERR_INVALID_STATE;
#endif
    ESP_LOGI(TAG, "SX1276 on SPI2: SCK=%d MISO=%d MOSI=%d NSS=%d RST=%d DIO0=%d, DIO1 not connected",
             LORA_SX1276_SCK_GPIO, LORA_SX1276_MISO_GPIO, LORA_SX1276_MOSI_GPIO,
             LORA_SX1276_NSS_GPIO, LORA_SX1276_RESET_GPIO, LORA_SX1276_DIO0_GPIO);
    s_fall_alert_queue = xQueueCreate(LORA_QUEUE_LENGTH, sizeof(lora_queue_item_t));
    if (s_fall_alert_queue == nullptr)
        return ESP_ERR_NO_MEM;
    // The radio starts inside the task (8 KB stack), not on the caller's (app_main's is 3.5 KB).
    if (xTaskCreate(lora_task, "lora", CONFIG_WISENTRY_LORA_TASK_STACK_SIZE, nullptr,
                    CONFIG_WISENTRY_LORA_TASK_PRIORITY, nullptr) != pdPASS) {
        vQueueDelete(s_fall_alert_queue);
        s_fall_alert_queue = nullptr;
        return ESP_ERR_NO_MEM;
    }
    return ESP_OK;
}

bool lora_manager_ready(void)
{
    return s_ready;
}

bool lora_manager_send(const uint8_t payload[LORA_PAYLOAD_LENGTH], bool alert)
{
    if (s_fall_alert_queue == nullptr || payload == nullptr)
        return false;
    if (!alert && uxQueueSpacesAvailable(s_fall_alert_queue) <= LORA_QUEUE_RESERVED_FOR_ALERTS)
        return false;
    lora_queue_item_t item = {};                  // Copied by the queue.
    memcpy(item.payload, payload, LORA_PAYLOAD_LENGTH);
    item.alert = alert;
    if (alert) {
        int64_t now = esp_timer_get_time();
        if (s_last_alert_queued_us != 0 && now - s_last_alert_queued_us < (int64_t)LORA_FALL_EVENT_COOLDOWN_MS * 1000)
            return false;
        if (xQueueSend(s_fall_alert_queue, &item, 0) != pdTRUE)
            return false;
        s_last_alert_queued_us = now;
        return true;
    }
    return xQueueSend(s_fall_alert_queue, &item, 0) == pdTRUE;
}
