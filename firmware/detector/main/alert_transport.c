#include "alert_transport.h"

#include "sdkconfig.h"

#if CONFIG_WISENTRY_ALERT_TRANSPORT_LORA

#include <inttypes.h>
#include <stdbool.h>
#include "esp_log.h"
#include "esp_timer.h"
#include "inference_task.h"
#include "lora_manager.h"
#include "lora_payload.h"
#include "wifi_connection.h"

static const char *TAG = "alert";                 // ESP-IDF log tag for this module.
static bool s_lora_started;                       // lora_manager_start succeeded.
static uint32_t s_sequence;                       // Last alarm number (inference task only).
static uint8_t s_heartbeat_sequence;              // Next heartbeat number (wraps at 256).
static bool s_link_seen;                          // Wi-Fi has connected at least once since boot.
#if CONFIG_WISENTRY_LORA_HEARTBEAT_INTERVAL_MIN > 0
static esp_timer_handle_t s_heartbeat_timer;      // Periodic heartbeat.
#endif

static lora_severity_t lora_severity(uplink_severity_t severity)
{
    switch (severity) {
    case UPLINK_SEVERITY_RECOVERED: return LORA_SEVERITY_RECOVERED;
    case UPLINK_SEVERITY_NO_RECOVERY: return LORA_SEVERITY_NO_RECOVERY;
    default: return LORA_SEVERITY_UNKNOWN;
    }
}

// Runs in the main task (boot), the event task (first link) and the esp_timer task.
static void send_heartbeat(bool boot)
{
    if (!s_lora_started)
        return;
    inference_status_t status;                    // Detector state for the flags.
    inference_get_status(&status);
    uint8_t flags = 0;                            // LORA_HEARTBEAT_* bits.
    if (status.enabled)
        flags |= LORA_HEARTBEAT_MODEL_LOADED;
    if (status.detecting)
        flags |= LORA_HEARTBEAT_DETECTING;
    if (status.incompatible)
        flags |= LORA_HEARTBEAT_INCOMPATIBLE;
    if (wifi_connection_is_connected())
        flags |= LORA_HEARTBEAT_WIFI_CONNECTED;
    if (boot)
        flags |= LORA_HEARTBEAT_BOOT;
    uint8_t payload[LORA_PAYLOAD_LENGTH];         // Encoded heartbeat.
    uint8_t sequence = s_heartbeat_sequence++;    // Heartbeats never run concurrently in practice.
    lora_payload_heartbeat(CONFIG_WISENTRY_LORA_ROOM_ID, sequence, status.csi_rate_dhz, flags, payload);
    if (lora_manager_send(payload, false))
        ESP_LOGI(TAG, "Heartbeat %u queued (flags 0x%02X)", (unsigned)sequence, (unsigned)payload[4]);
    else
        ESP_LOGW(TAG, "Heartbeat %u dropped: LoRa queue full", (unsigned)sequence);
}

#if CONFIG_WISENTRY_LORA_HEARTBEAT_INTERVAL_MIN > 0
static void on_heartbeat_timer(void *argument)
{
    (void)argument;
    send_heartbeat(false);
}
#endif

esp_err_t alert_transport_start(const device_config_t *config)
{
    (void)config;                                 // LoRa uses WISENTRY_LORA_ROOM_ID, not the provisioned room.
    esp_log_level_set("lora", ESP_LOG_INFO);
    esp_log_level_set(TAG, ESP_LOG_INFO);
    ESP_LOGW(TAG, "Alert transport: LoRaWAN, room %d. The backend uplink is off; Wi-Fi only carries CSI",
             CONFIG_WISENTRY_LORA_ROOM_ID);
    esp_err_t err = lora_manager_start();         // Result of the latest call.
    if (err != ESP_OK) {
        ESP_LOGE(TAG, "LoRaWAN unavailable (%s): alarms are only logged", esp_err_to_name(err));
        return ESP_OK;
    }
    s_lora_started = true;
    send_heartbeat(true);
#if CONFIG_WISENTRY_LORA_HEARTBEAT_INTERVAL_MIN > 0
    // The callback runs in the esp_timer task.
    const esp_timer_create_args_t timer_args = { .callback = on_heartbeat_timer, .name = "lora_heartbeat" };
    err = esp_timer_create(&timer_args, &s_heartbeat_timer);
    if (err == ESP_OK)
        err = esp_timer_start_periodic(s_heartbeat_timer,
                                       (uint64_t)CONFIG_WISENTRY_LORA_HEARTBEAT_INTERVAL_MIN * 60u * 1000000u);
    if (err != ESP_OK)
        ESP_LOGE(TAG, "LoRa heartbeat timer: %s", esp_err_to_name(err));
#endif
    return ESP_OK;
}

uint32_t alert_report_detected(uint16_t probability_permille, int64_t detected_us)
{
    (void)detected_us;
    if (++s_sequence == 0)                        // 0 means "not sent" to the caller.
        ++s_sequence;
    uint8_t payload[LORA_PAYLOAD_LENGTH];         // Encoded alarm.
    lora_payload_detected(CONFIG_WISENTRY_LORA_ROOM_ID, (uint8_t)s_sequence,
                          lora_payload_confidence_percent(probability_permille), payload);
    if (!lora_manager_send(payload, true))
        ESP_LOGE(TAG, "Fall %" PRIu32 " not sent: LoRa %s", s_sequence,
                 s_lora_started ? "queue full" : "unavailable");
    return s_sequence;
}

void alert_report_assessed(uint32_t sequence, int64_t detected_us, uint16_t probability_permille,
                           uplink_severity_t severity)
{
    (void)detected_us;
    if (sequence == 0)
        return;
    uint8_t payload[LORA_PAYLOAD_LENGTH];         // Encoded severity.
    lora_payload_assessed(CONFIG_WISENTRY_LORA_ROOM_ID, (uint8_t)sequence,
                          lora_payload_confidence_percent(probability_permille), lora_severity(severity),
                          payload);
    if (!lora_manager_send(payload, true))
        ESP_LOGE(TAG, "Severity of fall %" PRIu32 " not sent: LoRa %s", sequence,
                 s_lora_started ? "queue full" : "unavailable");
}

void alert_notify_link_up(void)
{
    // One heartbeat at the first connection shows over LoRa that the CSI link works.
    if (!s_link_seen) {
        s_link_seen = true;
        send_heartbeat(false);
    }
}

#else // CONFIG_WISENTRY_ALERT_TRANSPORT_WIFI

#include "uplink.h"

esp_err_t alert_transport_start(const device_config_t *config)
{
    return uplink_start(config);
}

uint32_t alert_report_detected(uint16_t probability_permille, int64_t detected_us)
{
    return uplink_report_detected(probability_permille, detected_us);
}

void alert_report_assessed(uint32_t sequence, int64_t detected_us, uint16_t probability_permille,
                           uplink_severity_t severity)
{
    uplink_report_assessed(sequence, detected_us, probability_permille, severity);
}

void alert_notify_link_up(void)
{
    uplink_notify_link_up();
}

#endif
