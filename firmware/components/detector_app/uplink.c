#include "uplink.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>
#include "freertos/FreeRTOS.h"
#include "freertos/semphr.h"
#include "freertos/task.h"
#include "esp_app_desc.h"
#include "esp_crt_bundle.h"
#include "esp_http_client.h"
#include "esp_log.h"
#include "esp_random.h"
#include "esp_system.h"
#include "esp_timer.h"
#include "esp_tls_errors.h"
#include "nvs.h"
#include "sdkconfig.h"
#include "inference_task.h"
#include "uplink/uplink_queue.h"
#include "wifi_connection.h"

#if CONFIG_WISENTRY_INFERENCE_ENABLE
// TLS handshakes are CPU-heavy: they must never delay the detector.
_Static_assert(CONFIG_WISENTRY_UPLINK_TASK_PRIORITY < CONFIG_WISENTRY_INFERENCE_TASK_PRIORITY,
               "WISENTRY_UPLINK_TASK_PRIORITY must be below WISENTRY_INFERENCE_TASK_PRIORITY");
#endif

#define EVENT_MAGIC 0x56455357u               // "WSEV": a persisted event record.
#define WAIT_MAX_MS 30000u                    // Longest sleep between checks.

// After Wi-Fi (re)connects, the first heartbeat waits for two detector statistics periods.
// Its CSI rate comes from the last finished period, and only the second period after the
// link came up is sure to have run entirely with pings going. Sent at once, it reported the
// time without Wi-Fi (0 Hz at boot) and so a false low_csi_rate until the next heartbeat.
#define LINK_UP_HEARTBEAT_DELAY_US ((int64_t)(2 * CONFIG_WISENTRY_INFERENCE_STATS_PERIOD_S + 2) * 1000000)

typedef struct {
    uint32_t magic;                           // EVENT_MAGIC.
    uint8_t stage;                            // uplink_stage_t.
    uint8_t severity;                         // uplink_severity_t.
    uint16_t probability_permille;            // Highest window probability.
    uint32_t boot;                            // Boot counter at detection.
    uint32_t sequence;                        // Event number within that boot.
    uint32_t age_ms;                          // Age when persisted (a lower bound after a reboot).
} persisted_event_t;

static const char *TAG = "uplink";            // ESP-IDF log tag for this module.
static device_config_t s_config;              // Backend URL, token and room.
static uplink_queue_t s_queue;                // Messages waiting for delivery (guarded by s_lock).
static SemaphoreHandle_t s_lock;              // Guards s_queue, s_sequence and s_slots_to_erase.
static TaskHandle_t s_task;                   // Delivery task.
static bool s_enabled;                        // A valid backend is configured.
static uint32_t s_sequence;                   // Last event number assigned in this boot.
static uint16_t s_used_slots;                 // NVS slots holding persisted events (task only).
static uint16_t s_slots_to_erase;             // Slots of evicted messages, erased by the task.
static char s_last_error[24];                 // Reported in heartbeats; empty after a success.
static uint32_t s_heartbeat_interval_s;       // Seconds between heartbeats.
static int64_t s_next_heartbeat_us;           // esp_timer time of the next heartbeat.
static volatile bool s_link_up;               // Wi-Fi reconnected since the last check.
static SemaphoreHandle_t s_saved;             // Given by the task when uplink_save_pending is done.
static volatile bool s_save_requested;        // uplink_save_pending is waiting.
static uplink_check_t s_transport_error;      // Why the last request got no response.
static esp_http_client_handle_t s_client;     // Kept open while messages are pending.
static const char *s_firmware;                // Firmware version.
static char s_user_agent[48];                 // "WiSentry/<version>".
static char s_authorization[8 + CONFIG_TOKEN_MAX]; // "Bearer <token>".
static char s_body[UPLINK_BODY_MAX + 1];      // Request body.
static char s_response[256];                  // Start of the response body.
static size_t s_response_len;                 // Bytes in s_response.
static uint32_t s_retry_after_s;              // Retry-After header of the last response.
static volatile bool s_backend_down;          // The last request was not delivered.
static volatile uplink_undelivered_hook_t s_undelivered_hook; // Alarm the first attempt did not deliver.

static void lock(void) { xSemaphoreTake(s_lock, portMAX_DELAY); }
static void unlock(void) { xSemaphoreGive(s_lock); }

// ------------------------------------------------------------------------------------------
// HTTP
// ------------------------------------------------------------------------------------------

static esp_err_t http_event(esp_http_client_event_t *event)
{
    if (event->event_id == HTTP_EVENT_ON_HEADER && event->header_key && event->header_value &&
        strcasecmp(event->header_key, "Retry-After") == 0) {
        s_retry_after_s = (uint32_t)strtoul(event->header_value, NULL, 10);
    } else if (event->event_id == HTTP_EVENT_ON_DATA && event->data_len > 0) {
        size_t room = sizeof(s_response) - 1 - s_response_len; // Space left.
        size_t count = (size_t)event->data_len < room ? (size_t)event->data_len : room;
        memcpy(s_response + s_response_len, event->data, count);
        s_response_len += count;
        s_response[s_response_len] = '\0';
    }
    return ESP_OK;
}

static void close_client(void)
{
    if (s_client != NULL) {
        esp_http_client_cleanup(s_client);
        s_client = NULL;
    }
}

// Translate the cause of a failed connection for the setup status.
static uplink_check_t classify_transport(esp_err_t err, esp_err_t tls)
{
    switch (tls) {
    case ESP_ERR_ESP_TLS_CANNOT_RESOLVE_HOSTNAME: return UPLINK_CHECK_DNS;
    case ESP_ERR_ESP_TLS_CONNECTION_TIMEOUT:
    case ESP_ERR_ESP_TLS_SERVER_HANDSHAKE_TIMEOUT: return UPLINK_CHECK_TIMEOUT;
    case ESP_ERR_ESP_TLS_CANNOT_CREATE_SOCKET:
    case ESP_ERR_ESP_TLS_FAILED_CONNECT_TO_HOST: return UPLINK_CHECK_CONNECT;
    default: break;
    }
    if (tls >= ESP_ERR_MBEDTLS_CERT_PARTLY_OK && tls <= ESP_ERR_MBEDTLS_SSL_READ_FAILED)
        return UPLINK_CHECK_TLS;
    if (err == ESP_ERR_HTTP_EAGAIN || err == ESP_ERR_HTTP_READ_TIMEOUT)
        return UPLINK_CHECK_TIMEOUT;
    return err == ESP_ERR_HTTP_CONNECT ? UPLINK_CHECK_CONNECT : UPLINK_CHECK_OTHER;
}

// POST s_body to the backend. Returns the HTTP status, or -1 without a response.
static int post(const char *path, int length)
{
    char url[CONFIG_URL_MAX + 24];            // Base URL plus the endpoint path.
    s_transport_error = UPLINK_CHECK_OTHER;
    snprintf(url, sizeof(url), "%s%s", s_config.backend_url, path);
    if (s_client == NULL) {
        esp_http_client_config_t config = {
            .url = url,
            .method = HTTP_METHOD_POST,
            .timeout_ms = 10000,
            .user_agent = s_user_agent,
            .event_handler = http_event,
            .crt_bundle_attach = esp_crt_bundle_attach, // Public CAs (ignored for http://).
            .buffer_size = 1024,
            .buffer_size_tx = 1024,
            .keep_alive_enable = true,
        };
        s_client = esp_http_client_init(&config);
        if (s_client == NULL) {
            snprintf(s_last_error, sizeof(s_last_error), "client");
            s_backend_down = true;
            return -1;
        }
    } else if (esp_http_client_set_url(s_client, url) != ESP_OK) {
        close_client();
        snprintf(s_last_error, sizeof(s_last_error), "url");
        s_backend_down = true;
        return -1;
    }
    esp_http_client_set_method(s_client, HTTP_METHOD_POST);
    esp_http_client_set_header(s_client, "Content-Type", "application/json");
    esp_http_client_set_header(s_client, "Authorization", s_authorization);
    esp_http_client_set_post_field(s_client, s_body, length);
    s_response_len = 0;
    s_response[0] = '\0';
    s_retry_after_s = 0;
    esp_err_t err = esp_http_client_perform(s_client);
    if (err != ESP_OK) {
        int mbedtls_error = 0;                // Negative mbedTLS code of the last TLS failure.
        int certificate_flags = 0;            // MBEDTLS_X509_BADCERT_* bits; 0x8 means no trusted root.
        esp_err_t tls = esp_http_client_get_and_clear_last_tls_error(s_client, &mbedtls_error, &certificate_flags);
        s_transport_error = classify_transport(err, tls);
        if (tls != ESP_OK)
            ESP_LOGW(TAG, "request failed: %s, mbedTLS -0x%04x, certificate flags 0x%x", esp_err_to_name(tls),
                     (unsigned)-mbedtls_error, (unsigned)certificate_flags);
        snprintf(s_last_error, sizeof(s_last_error), "%s",
                 err == ESP_ERR_HTTP_CONNECT ? "connect" : (err == ESP_ERR_HTTP_EAGAIN ? "timeout" : "transport"));
        close_client();                       // Start from a fresh connection next time.
        s_backend_down = true;
        return -1;
    }
    int status = esp_http_client_get_status_code(s_client);
    s_backend_down = status < 200 || status >= 300;
    if (status >= 200 && status < 300)
        s_last_error[0] = '\0';
    else
        snprintf(s_last_error, sizeof(s_last_error), "%s_%d", (status == 401 || status == 403) ? "auth" : "http",
                 status);
    return status;
}

// ------------------------------------------------------------------------------------------
// Persistence (NVS keys ev0..ev15)
// ------------------------------------------------------------------------------------------

static void slot_key(int slot, char key[8]) { snprintf(key, 8, "ev%d", slot); }

static void erase_slot(int slot)
{
    nvs_handle_t handle;                      // Read-write handle.
    char key[8];                              // "evN".
    slot_key(slot, key);
    if (nvs_open(CONFIG_STORE_NAMESPACE, NVS_READWRITE, &handle) == ESP_OK) {
        (void)nvs_erase_key(handle, key);
        (void)nvs_commit(handle);
        nvs_close(handle);
    }
    s_used_slots &= (uint16_t)~(1u << slot);
}

// Find the entry for (boot, sequence, stage); returns its index or -1. Call with s_lock held.
static int find_entry(uint32_t boot, uint32_t sequence, uint8_t stage)
{
    for (int i = 0; i < s_queue.count; ++i)
        if (s_queue.entries[i].boot == boot && s_queue.entries[i].sequence == sequence &&
            s_queue.entries[i].stage == stage)
            return i;
    return -1;
}

// Write a copy of a queued entry to a free NVS slot and record the slot in the queue.
static void persist(const uplink_entry_t *entry, int64_t now)
{
    int slot = -1;                            // First free slot.
    for (int i = 0; i < UPLINK_QUEUE_CAPACITY && slot < 0; ++i)
        if (!(s_used_slots & (1u << i)))
            slot = i;
    if (slot < 0)
        return;
    persisted_event_t record = { EVENT_MAGIC, entry->stage, entry->severity, entry->probability_permille,
                                 entry->boot, entry->sequence, uplink_entry_age_ms(entry, now) };
    nvs_handle_t handle;                      // Read-write handle.
    char key[8];                              // "evN".
    slot_key(slot, key);
    if (nvs_open(CONFIG_STORE_NAMESPACE, NVS_READWRITE, &handle) != ESP_OK)
        return;
    esp_err_t err = nvs_set_blob(handle, key, &record, sizeof(record));
    if (err == ESP_OK)
        err = nvs_commit(handle);
    nvs_close(handle);
    if (err != ESP_OK)
        return;
    s_used_slots |= (uint16_t)(1u << slot);
    lock();
    int index = find_entry(entry->boot, entry->sequence, entry->stage);
    if (index >= 0)
        s_queue.entries[index].nvs_slot = (int8_t)slot;
    unlock();
    if (index < 0)
        erase_slot(slot);                     // Delivered or evicted meanwhile.
}

static void persist_unsaved(int64_t now)
{
    for (int i = 0; i < UPLINK_QUEUE_CAPACITY; ++i) {
        uplink_entry_t copy = { 0 };          // Entry to persist, copied under the lock.
        bool found = false;                   // An unsaved entry exists at position i.
        lock();
        if (i < s_queue.count && s_queue.entries[i].nvs_slot < 0) {
            copy = s_queue.entries[i];
            found = true;
        }
        unlock();
        if (found)
            persist(&copy, now);
    }
}

static void restore_persisted(void)
{
    nvs_handle_t handle;                      // Read-only handle.
    if (nvs_open(CONFIG_STORE_NAMESPACE, NVS_READONLY, &handle) != ESP_OK)
        return;
    int64_t now = esp_timer_get_time();
    int restored = 0;                         // Entries loaded.
    for (int slot = 0; slot < UPLINK_QUEUE_CAPACITY; ++slot) {
        persisted_event_t record;             // Stored message.
        size_t size = sizeof(record);         // In: buffer size; out: blob size.
        char key[8];                          // "evN".
        slot_key(slot, key);
        if (nvs_get_blob(handle, key, &record, &size) != ESP_OK || size != sizeof(record) ||
            record.magic != EVENT_MAGIC)
            continue;
        uplink_entry_t entry = { record.stage, record.severity, record.probability_permille, record.boot,
                                 record.sequence, now, record.age_ms, 0, 0, (int8_t)slot };
        lock();
        (void)uplink_queue_push(&s_queue, &entry, NULL);
        unlock();
        s_used_slots |= (uint16_t)(1u << slot);
        ++restored;
    }
    nvs_close(handle);
    if (restored)
        ESP_LOGW(TAG, "restored %d undelivered message(s) from NVS", restored);
}

// ------------------------------------------------------------------------------------------
// Messages
// ------------------------------------------------------------------------------------------

static const char *reset_reason_name(void)
{
    switch (esp_reset_reason()) {
    case ESP_RST_POWERON: return "power_on";
    case ESP_RST_SW: return "software";
    case ESP_RST_PANIC: return "panic";
    case ESP_RST_INT_WDT:
    case ESP_RST_TASK_WDT:
    case ESP_RST_WDT: return "watchdog";
    case ESP_RST_BROWNOUT: return "brownout";
    default: return "other";
    }
}

static void make_all_due(int64_t now)
{
    lock();
    for (int i = 0; i < s_queue.count; ++i)
        s_queue.entries[i].next_attempt_us = now;
    unlock();
}

// POST one heartbeat. `state` is NULL in normal operation, where it follows the detector.
// Returns the HTTP status, or -1 without a response.
static int post_heartbeat(const char *state, int8_t rssi, uint8_t channel)
{
    inference_status_t inference;             // Detector state.
    inference_get_status(&inference);
    uint32_t warnings = 0;                    // UPLINK_WARN_* bits.
    if (inference.enabled && inference.model_wifi_channel && channel && channel != inference.model_wifi_channel)
        warnings |= UPLINK_WARN_CHANNEL_MISMATCH;
    if (inference.enabled && inference.csi_rate_dhz < 800)
        warnings |= UPLINK_WARN_LOW_CSI_RATE;
    lock();
    uint32_t pending = s_queue.count;         // Messages waiting.
    if (s_queue.evicted)
        warnings |= UPLINK_WARN_QUEUE_FULL;
    unlock();
    if (state == NULL)
        state = !inference.enabled ? "no_model"
              : inference.incompatible ? "model_incompatible"
              : inference.detecting ? "detecting" : "warming_up";
    uplink_heartbeat_fields_t fields = {
        .device_id = config_store_device_id(),
        .firmware = s_firmware,
        .boot_count = config_store_boot_count(),
        .uptime_s = (uint32_t)(esp_timer_get_time() / 1000000),
        .reset_reason = reset_reason_name(),
        .state = state,
        .room_id = s_config.room_id,
        .rssi = rssi,
        .wifi_channel = channel,
        .csi_rate_dhz = inference.csi_rate_dhz,
        .model_id = inference.model_id,
        .model_hash = inference.model_hash,
        .model_source = inference.model_source,
        .model_status = !inference.enabled ? "none" : (inference.incompatible ? "incompatible" : "ok"),
        .warnings = warnings,
        .pending_events = pending,
        .last_error = s_last_error,
        .free_heap = (uint32_t)esp_get_free_heap_size(),
    };
    int length = uplink_format_heartbeat(s_body, sizeof(s_body), &fields);
    if (length < 0) {
        snprintf(s_last_error, sizeof(s_last_error), "body");
        return -1;
    }
    return post("/v1/heartbeat", length);
}

static void send_heartbeat(void)
{
    int8_t rssi = 0;                          // Link quality.
    uint8_t channel = 0;                      // Current channel.
    (void)wifi_connection_get_ap_info(&rssi, &channel);
    int status = post_heartbeat(NULL, rssi, channel);
    if (status >= 200 && status < 300) {
        uint32_t interval = uplink_parse_heartbeat_interval(s_response, s_response_len);
        if (interval)
            s_heartbeat_interval_s = interval;
        make_all_due(esp_timer_get_time());   // The backend is reachable: retry waiting messages now.
    }
    ESP_LOGW(TAG, "heartbeat -> %d%s%s", status, s_last_error[0] ? " " : "", s_last_error);
}

// Try the oldest message if it is due. Returns true when it left the queue (delivered or
// dropped), so the caller can continue with the next one.
static bool send_front(int64_t now)
{
    uplink_entry_t entry = { 0 };             // Copy of the message being sent.
    lock();
    uplink_entry_t *front = uplink_queue_front(&s_queue);
    bool due = front != NULL && front->next_attempt_us <= now;
    if (due)
        entry = *front;
    unlock();
    if (!due)
        return false;

    inference_status_t inference;             // Model identity for the message.
    inference_get_status(&inference);
    uplink_event_fields_t fields = {
        .device_id = config_store_device_id(),
        .boot = entry.boot,
        .sequence = entry.sequence,
        .stage = (uplink_stage_t)entry.stage,
        .severity = (uplink_severity_t)entry.severity,
        .age_ms = uplink_entry_age_ms(&entry, now),
        .room_id = s_config.room_id,
        .room_name = s_config.room_name,
        .probability_permille = entry.probability_permille,
        .model_id = inference.model_id,
        .model_hash = inference.model_hash,
        .firmware = s_firmware,
    };
    int length = uplink_format_event(s_body, sizeof(s_body), &fields);
    int status = length < 0 ? 400 : post("/v1/events", length); // A body that cannot be built is permanent.
    uplink_outcome_t outcome = uplink_classify(status);
    uint32_t delay_ms = 0;                    // Wait before the next attempt.
    int erase = -1;                           // NVS slot to erase after delivery.
    bool needs_persist = false;               // First failure of a message not yet in NVS.
    uplink_entry_t failed = { 0 };            // Updated copy to persist.

    lock();
    int index = find_entry(entry.boot, entry.sequence, entry.stage);
    if (index >= 0) {
        uplink_entry_t *current = &s_queue.entries[index];
        if (outcome == UPLINK_DELIVERED || outcome == UPLINK_DROP) {
            erase = current->nvs_slot;
            memmove(current, current + 1, (size_t)(s_queue.count - index - 1) * sizeof(*current));
            --s_queue.count;
        } else {
            ++current->attempts;
            delay_ms = uplink_retry_delay_ms(outcome, current->attempts, s_retry_after_s, esp_random());
            current->next_attempt_us = now + (int64_t)delay_ms * 1000;
            needs_persist = current->nvs_slot < 0;
            failed = *current;
        }
    }
    unlock();

    if (erase >= 0)
        erase_slot(erase);
    if (needs_persist)
        persist(&failed, now);
    uplink_undelivered_hook_t hook = s_undelivered_hook; // Read once: it may change meanwhile.
    if (hook != NULL && outcome != UPLINK_DELIVERED && entry.attempts == 0 && entry.stage == UPLINK_STAGE_DETECTED)
        hook(entry.sequence, entry.probability_permille);
    ESP_LOGW(TAG, "event %s-%lu-%lu %s -> %d%s", config_store_device_id(), (unsigned long)entry.boot,
             (unsigned long)entry.sequence, entry.stage == UPLINK_STAGE_DETECTED ? "detected" : "assessed", status,
             outcome == UPLINK_DROP ? " (dropped)" : (outcome == UPLINK_DELIVERED ? "" : " (will retry)"));
    return outcome == UPLINK_DELIVERED || outcome == UPLINK_DROP;
}

// ------------------------------------------------------------------------------------------
// Task
// ------------------------------------------------------------------------------------------

static uint32_t next_wait_ms(int64_t now)
{
    int64_t wake = s_next_heartbeat_us;       // Earliest moment something is due.
    lock();
    uplink_entry_t *front = uplink_queue_front(&s_queue);
    if (front != NULL && front->next_attempt_us < wake)
        wake = front->next_attempt_us;
    unlock();
    if (wake <= now)
        return 0;
    int64_t wait = (wake - now) / 1000;       // Milliseconds until then.
    return wait > WAIT_MAX_MS ? WAIT_MAX_MS : (uint32_t)wait;
}

static void erase_evicted(void)
{
    lock();
    uint16_t slots = s_slots_to_erase;        // Slots of messages evicted since the last check.
    s_slots_to_erase = 0;
    unlock();
    for (int slot = 0; slot < UPLINK_QUEUE_CAPACITY; ++slot)
        if (slots & (1u << slot))
            erase_slot(slot);
}

static void uplink_task(void *argument)
{
    (void)argument;
    restore_persisted();
    for (;;) {
        // Offline, nothing can be sent: sleep until uplink_notify_link_up or the next check.
        uint32_t wait_ms = wifi_connection_is_connected() ? next_wait_ms(esp_timer_get_time()) : WAIT_MAX_MS;
        (void)ulTaskNotifyTake(pdTRUE, pdMS_TO_TICKS(wait_ms));
        erase_evicted();
        int64_t now = esp_timer_get_time();
        if (s_save_requested) {
            persist_unsaved(now);
            s_save_requested = false;
            xSemaphoreGive(s_saved);
            vTaskSuspend(NULL);               // A restart follows: start no new request.
        }
        if (!wifi_connection_is_connected()) {
            persist_unsaved(now);             // Survive a power cut while offline.
            close_client();
            continue;
        }
        if (s_link_up) {
            s_link_up = false;
            int64_t interval = (int64_t)s_heartbeat_interval_s * 1000000; // Regular spacing.
            s_next_heartbeat_us = now + (LINK_UP_HEARTBEAT_DELAY_US < interval ? LINK_UP_HEARTBEAT_DELAY_US
                                                                               : interval);
            make_all_due(now);                // Waiting events still go out right away.
        }
        if (now >= s_next_heartbeat_us) {
            send_heartbeat();
            s_next_heartbeat_us = esp_timer_get_time() + (int64_t)s_heartbeat_interval_s * 1000000;
        }
        while (wifi_connection_is_connected() && send_front(esp_timer_get_time())) {
        }
        lock();
        bool empty = s_queue.count == 0;      // Nothing left to send soon.
        unlock();
        if (empty)
            close_client();                   // Frees the TLS session between bursts.
    }
}

// ------------------------------------------------------------------------------------------
// Public interface
// ------------------------------------------------------------------------------------------

static void enqueue(const uplink_entry_t *entry)
{
    uplink_entry_t evicted;                   // Message dropped to make room.
    lock();
    if (uplink_queue_push(&s_queue, entry, &evicted) && evicted.nvs_slot >= 0)
        s_slots_to_erase |= (uint16_t)(1u << evicted.nvs_slot);
    unlock();
    if (s_task != NULL)
        xTaskNotifyGive(s_task);
}

uint32_t uplink_report_detected(uint16_t probability_permille, int64_t detected_us)
{
    if (!s_enabled)
        return 0;
    lock();
    uint32_t sequence = ++s_sequence;         // Event number within this boot.
    unlock();
    uplink_entry_t entry = { UPLINK_STAGE_DETECTED, UPLINK_SEVERITY_PENDING, probability_permille,
                             config_store_boot_count(), sequence, detected_us, 0, 0, 0, -1 };
    enqueue(&entry);
    return sequence;
}

void uplink_report_assessed(uint32_t sequence, int64_t detected_us, uint16_t probability_permille,
                            uplink_severity_t severity)
{
    if (!s_enabled || sequence == 0)
        return;
    uplink_entry_t entry = { UPLINK_STAGE_ASSESSED, (uint8_t)severity, probability_permille,
                             config_store_boot_count(), sequence, detected_us, 0, 0, 0, -1 };
    enqueue(&entry);
}

bool uplink_backend_reachable(void)
{
    return s_enabled && !s_backend_down;
}

void uplink_set_undelivered_hook(uplink_undelivered_hook_t hook)
{
    s_undelivered_hook = hook;
}

void uplink_notify_link_up(void)
{
    s_link_up = true;
    if (s_task != NULL)
        xTaskNotifyGive(s_task);
}

void uplink_save_pending(uint32_t timeout_ms)
{
    if (s_task == NULL)
        return;
    s_save_requested = true;
    xTaskNotifyGive(s_task);
    (void)xSemaphoreTake(s_saved, pdMS_TO_TICKS(timeout_ms)); // The task may be inside a slow request.
}

void uplink_discard_pending(void)
{
    if (s_lock != NULL) {                     // NULL when nothing was sent in this boot.
        lock();
        s_queue.count = 0;
        unlock();
    }
    nvs_handle_t handle;                      // Read-write handle.
    if (nvs_open(CONFIG_STORE_NAMESPACE, NVS_READWRITE, &handle) != ESP_OK)
        return;
    for (int slot = 0; slot < UPLINK_QUEUE_CAPACITY; ++slot) {
        char key[8];                          // "evN".
        slot_key(slot, key);
        (void)nvs_erase_key(handle, key);     // Most slots are empty.
    }
    (void)nvs_commit(handle);
    nvs_close(handle);
}

// Copy the configuration and prepare the request headers and the queue.
static esp_err_t prepare(const device_config_t *config)
{
    s_config = *config;
    s_enabled = config->backend_valid;
    const esp_app_desc_t *app = esp_app_get_description(); // Firmware version.
    s_firmware = app != NULL ? app->version : "unknown";
    snprintf(s_user_agent, sizeof(s_user_agent), "WiSentry/%s", s_firmware);
    snprintf(s_authorization, sizeof(s_authorization), "Bearer %s", config->device_token);
    s_heartbeat_interval_s = config->heartbeat_interval_s;
    s_last_error[0] = '\0';
    uplink_queue_init(&s_queue);
    if (s_lock == NULL)
        s_lock = xSemaphoreCreateMutex();
    if (s_saved == NULL)
        s_saved = xSemaphoreCreateBinary();
    return s_lock != NULL && s_saved != NULL ? ESP_OK : ESP_ERR_NO_MEM;
}

uplink_check_t uplink_check_backend(const device_config_t *config, int8_t rssi, uint8_t wifi_channel,
                                    uint16_t *http_status)
{
    *http_status = 0;
    if (prepare(config) != ESP_OK)
        return UPLINK_CHECK_OTHER;
    int status = post_heartbeat("provisioning", rssi, wifi_channel);
    close_client();
    ESP_LOGW(TAG, "backend check -> %d%s%s", status, s_last_error[0] ? " " : "", s_last_error);
    if (status < 0)
        return s_transport_error;
    *http_status = (uint16_t)status;
    return status >= 200 && status < 300 ? UPLINK_CHECK_OK : UPLINK_CHECK_HTTP_STATUS;
}

esp_err_t uplink_start(const device_config_t *config)
{
    esp_err_t err = prepare(config);
    if (err != ESP_OK)
        return err;
    if (!s_enabled) {
        ESP_LOGW(TAG, "no backend configured: alarms are only logged (device %s)", config_store_device_id());
        return ESP_OK;
    }
    if (xTaskCreate(uplink_task, "uplink", CONFIG_WISENTRY_UPLINK_TASK_STACK_SIZE, NULL,
                    CONFIG_WISENTRY_UPLINK_TASK_PRIORITY, &s_task) != pdPASS)
        return ESP_ERR_NO_MEM;
    ESP_LOGW(TAG, "backend %s, device %s, boot %lu, room %s", s_config.backend_url, config_store_device_id(),
             (unsigned long)config_store_boot_count(), s_config.room_id);
    return ESP_OK;
}
