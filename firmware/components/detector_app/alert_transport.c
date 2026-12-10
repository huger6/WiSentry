#include "alert_transport.h"

#include "sdkconfig.h"
#include "uplink.h"

#if CONFIG_WISENTRY_LORA_ENABLE
#include "esp_log.h"
#include "lora_manager.h"
#include "lora_payload.h"
#include "wifi_connection.h"

static const char *TAG = "alert";
static bool s_lora_started;                       // The LoRa task runs (credentials present).
static volatile uint32_t s_lora_sequence;         // Last alarm queued for LoRa (0: none or no backend).

// Queue the LoRa copy of alarm `sequence` once. Never waits: the radio task sends it.
static void queue_lora_fall(uint32_t sequence, uint16_t probability_permille, const char *reason)
{
    if (sequence != 0 && sequence == s_lora_sequence)
        return;
    uint8_t payload[LORA_PAYLOAD_LENGTH];         // Room, fall, confidence.
    lora_payload_detected(CONFIG_WISENTRY_LORA_ROOM_ID, lora_payload_confidence_percent(probability_permille),
                          payload);
    if (lora_manager_send(payload, true)) {
        s_lora_sequence = sequence;
        ESP_LOGW(TAG, "Fall alert queued for LoRa: %s", reason);
    } else {
        ESP_LOGW(TAG, "Fall alert not queued for LoRa (cooldown or queue full)");
    }
}

// The backend did not take the alarm on its first attempt: no internet, server down, ...
// Runs in the uplink task.
static void on_undelivered(uint32_t sequence, uint16_t probability_permille)
{
    queue_lora_fall(sequence, probability_permille, "the backend did not receive it");
}
#endif

esp_err_t alert_transport_start(const device_config_t *config)
{
    // Keep the existing HTTPS/API queue and task active independently of radio status.
    esp_err_t wifi_err = uplink_start(config);
#if CONFIG_WISENTRY_LORA_ENABLE
    esp_log_level_set("lora", ESP_LOG_INFO);
    esp_log_level_set("alert", ESP_LOG_INFO);
    // A missing or broken radio only affects LoRa: the radio task keeps retrying it.
    esp_err_t lora_err = lora_manager_start();
    if (lora_err != ESP_OK) {
        ESP_LOGE(TAG, "LoRaWAN unavailable (%s); Wi-Fi/API alerts remain active", esp_err_to_name(lora_err));
    } else {
        s_lora_started = true;
        uplink_set_undelivered_hook(on_undelivered);
    }
#endif
    return wifi_err;
}

uint32_t alert_report_detected(uint16_t probability_permille, int64_t detected_us)
{
    // This remains the authoritative backend event ID and follows the original Wi-Fi path.
    uint32_t sequence = uplink_report_detected(probability_permille, detected_us);
#if CONFIG_WISENTRY_LORA_ENABLE
    // LoRa carries the alarm when the API cannot: now if that is already known, otherwise
    // on_undelivered does it when the first delivery attempt fails.
    if (s_lora_started) {
        if (!wifi_connection_is_connected())
            queue_lora_fall(sequence, probability_permille, "Wi-Fi is disconnected");
        else if (!uplink_backend_reachable())
            queue_lora_fall(sequence, probability_permille, "the backend is unreachable");
        else
            ESP_LOGI(TAG, "LoRa on standby: the API is sending the alarm");
    }
#endif
    return sequence;
}

void alert_report_assessed(uint32_t sequence, int64_t detected_us, uint16_t probability_permille,
                           uplink_severity_t severity)
{
    // The existing richer assessed event continues to go to the API; the compact LoRa
    // protocol intentionally carries only heartbeat/fall plus confidence.
    uplink_report_assessed(sequence, detected_us, probability_permille, severity);
}

void alert_notify_link_up(void)
{
    uplink_notify_link_up();
}
