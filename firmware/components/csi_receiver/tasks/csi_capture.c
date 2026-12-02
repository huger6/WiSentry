#include <string.h>
#include <stdbool.h>

#include "esp_timer.h"
#include "esp_wifi.h"
#include "esp_heap_caps.h"
#include "tasks/csi_capture.h"
#include "tasks/csi_packet.h"
#include "tasks/csi_frame_filter.h"
#include "csi_config.h"
#include "diagnostics.h"
#include "freertos/portmacro.h"

static QueueHandle_t s_csi_queue;           // Queue of pool-slot indices awaiting telemetry.
static QueueHandle_t s_free_slots;          // Queue of pool-slot indices available for capture.
static csi_packet_t s_pool[CSI_POOL_SLOTS]; // Fixed storage for captured CSI packets.
static uint8_t s_emitter_bssid[6];          // SoftAP BSSID used to filter emitter packets.
#if CSI_FILTER_OWN_MAC
static uint8_t s_station_mac[6]; // Station MAC used by the optional destination filter.
#endif
static volatile uint32_t s_callbacks_received; // Number of callbacks delivered by the Wi-Fi driver.
static volatile uint32_t s_wrong_mac;          // Packets rejected by MAC filters.
static volatile uint32_t s_wrong_len;          // Packets rejected by length validation.
static volatile uint32_t s_queued;             // Packets successfully placed on the telemetry queue.
static volatile uint32_t s_queue_full;         // Packets lost because the telemetry queue was full.
static volatile uint32_t s_alloc_fail;         // Reserved counter for allocation failures.
static volatile uint32_t s_pool_exhausted;     // Packets lost because no pool slot was free.
static volatile uint32_t s_sequence;           // Sequence assigned to the next accepted packet.
static uint32_t s_heap_free_start;             // Free 8-bit-capable heap measured at capture start.
static bool s_timestamp_measured;              // Whether the initial timestamp comparison is complete.
static bool s_use_rx_timestamp;                // Selects the Wi-Fi RX clock when it has less jitter.
static uint32_t s_previous_rx_timestamp;       // Previous 32-bit Wi-Fi RX timestamp.
static uint64_t s_extended_rx_timestamp;       // Wi-Fi RX timestamp extended across 32-bit wrap, starting at the ESP timer value.
static uint64_t s_previous_timer_timestamp;    // Previous ESP timer timestamp.
static uint64_t s_timer_jitter;                // Accumulated ESP timer interval error in microseconds.
static uint64_t s_rx_jitter;                   // Accumulated Wi-Fi RX interval error in microseconds.
static uint32_t s_jitter_samples;              // Number of accepted intervals used for comparison.
static portMUX_TYPE s_session_mux = portMUX_INITIALIZER_UNLOCKED;
static volatile bool s_session_enabled;
static volatile uint32_t s_callbacks_active;

// Filter each driver callback, timestamp accepted packets, and enqueue a pool
// slot instead of copying packet data through the FreeRTOS queue.
static void csi_receive_callback(void *context, wifi_csi_info_t *data)
{
    (void)context;

    portENTER_CRITICAL(&s_session_mux);
    if (!s_session_enabled) { portEXIT_CRITICAL(&s_session_mux); return; }
    ++s_callbacks_active;
    portEXIT_CRITICAL(&s_session_mux);

    ++s_callbacks_received;
    if (data == NULL)
    {
        goto callback_done;
    }
    if (memcmp(data->mac, s_emitter_bssid, sizeof(s_emitter_bssid)) != 0)
    {
        ++s_wrong_mac;
        goto callback_done;
    }
    // Apply type filtering after BSSID matching but before sequence assignment
    // and clock measurement, so rejected beacons do not create false gaps or
    // skew the intervals used to select the timestamp clock.
    csi_frame_classification_t frame = csi_classify_frame(
        data->hdr, CSI_FILTER_FRAME_TYPE, CSI_ACCEPTED_FRAME_KEY);
#if CSI_FRAME_DIAGNOSTICS
    // Keep every BSSID match visible in histogram A before type/length/MAC
    // filters. ESP-IDF frees callback data when this callback returns.
    bool retry = false;
    if (frame.hdr_valid)
    {
        uint8_t frame_control_1 = data->hdr[1];
        retry = (frame_control_1 & (1U << 3)) != 0;
    }
    diagnostics_record_csi_frame(frame.hdr_valid, frame.type_subtype_key, retry,
                                 (uint8_t)data->rx_ctrl.rate,
                                 (uint8_t)data->rx_ctrl.cur_bb_format,
                                 data->payload_len, data->payload == NULL,
                                 !frame.accepted);
#endif
    if (!frame.accepted)
    {
        goto callback_done;
    }
    if (CSI_EXPECTED_LEN != 0 && data->len != CSI_EXPECTED_LEN)
    {
        ++s_wrong_len;
        goto callback_done;
    }
#if CSI_FILTER_OWN_MAC
    if (memcmp(data->dmac, s_station_mac, sizeof(s_station_mac)) != 0)
    {
        ++s_wrong_mac;
        goto callback_done;
    }
#endif
    uint32_t sequence = s_sequence++; // Sequence assigned before pool or queue loss can occur.
    if (data->buf == NULL || data->len == 0 || s_csi_queue == NULL)
    {
        goto callback_done;
    }

    uint64_t timer_timestamp = (uint64_t)esp_timer_get_time(); // Current ESP monotonic timestamp.
    uint32_t rx_timestamp = data->rx_ctrl.timestamp;           // Current hardware RX timestamp.
    if (s_jitter_samples != 0)
    {
        uint64_t timer_interval = timer_timestamp - s_previous_timer_timestamp; // ESP timer interval.
        uint32_t rx_interval = rx_timestamp - s_previous_rx_timestamp;          // RX clock interval.
        uint64_t expected = (uint64_t)PING_INTERVAL_MS * 1000;                  // Expected ping interval.
        if (s_jitter_samples < 64)
        {
            s_timer_jitter += timer_interval > expected ? timer_interval - expected : expected - timer_interval;
            s_rx_jitter += rx_interval > expected ? rx_interval - expected : expected - rx_interval;
        }
        s_extended_rx_timestamp += rx_interval;
        if (s_jitter_samples < 64 && ++s_jitter_samples == 64)
            s_timestamp_measured = true;
    }
    else
    {
        // Start the extended RX clock at the ESP timer value, not at the raw
        // 32-bit RX value: both clocks then agree when the source switches after
        // the jitter measurement, so the CSI timestamps never jump backwards.
        s_extended_rx_timestamp = timer_timestamp;
        s_jitter_samples = 1;
    }
    s_previous_rx_timestamp = rx_timestamp;
    s_previous_timer_timestamp = timer_timestamp;
    if (s_timestamp_measured)
        s_use_rx_timestamp = s_rx_jitter < s_timer_jitter;
    uint8_t slot; // Pool slot reserved for this packet.
    if (xQueueReceive(s_free_slots, &slot, 0) != pdTRUE)
    {
        ++s_pool_exhausted;
        goto callback_done;
    }
    csi_packet_t *packet = &s_pool[slot]; // Packet storage filled for telemetry.
    *packet = (csi_packet_t){
        // Use the ESP32 monotonic clock at CSI callback time, not the host receive time.
        .timestamp_us = s_use_rx_timestamp ? s_extended_rx_timestamp : timer_timestamp,
        .sequence = sequence,
        .channel = data->rx_ctrl.channel,
        .rssi = data->rx_ctrl.rssi,
        .len = data->len,
    };
    if (data->len > CSI_SLOT_PAYLOAD_MAX)
    {
        ++s_wrong_len;
        xQueueSend(s_free_slots, &slot, 0);
        goto callback_done;
    }
    memcpy(packet->csi_data, data->buf, data->len);
    if (xQueueSend(s_csi_queue, &slot, 0) != pdTRUE)
    {
        ++s_queue_full;
        xQueueSend(s_free_slots, &slot, 0);
        goto callback_done;
    }
    ++s_queued;
callback_done:
    portENTER_CRITICAL(&s_session_mux);
    --s_callbacks_active;
    portEXIT_CRITICAL(&s_session_mux);
}

// Allocate the capture queues, configure the CSI callback, and enable CSI.
esp_err_t csi_capture_start(QueueHandle_t csi_queue, const uint8_t emitter_bssid[6])
{
    if (csi_queue == NULL || emitter_bssid == NULL)
    {
        return ESP_ERR_INVALID_ARG;
    }
    s_csi_queue = csi_queue; // Queue shared with the telemetry task.
    s_session_enabled = false;
    s_free_slots = xQueueCreate(CSI_POOL_SLOTS, sizeof(uint8_t));
    if (s_free_slots == NULL)
        return ESP_ERR_NO_MEM;
    s_heap_free_start = (uint32_t)heap_caps_get_free_size(MALLOC_CAP_8BIT);
    for (uint8_t i = 0; i < CSI_POOL_SLOTS; ++i) // Seed every slot.
        xQueueSend(s_free_slots, &i, 0);
    memcpy(s_emitter_bssid, emitter_bssid, sizeof(s_emitter_bssid));
#if CSI_FILTER_OWN_MAC
    esp_err_t err = esp_wifi_get_mac(WIFI_IF_STA, s_station_mac); // Result of reading the station MAC.
    if (err != ESP_OK)
    {
        return err;
    }
#endif
    ESP_ERROR_CHECK(esp_wifi_set_csi_rx_cb(csi_receive_callback, NULL));

    wifi_csi_config_t config = {0}; // CSI acquisition options passed to ESP-IDF.
    config.enable = 1;
    config.acquire_csi_legacy = 1;
    config.acquire_csi_force_lltf = 1;
    config.acquire_csi_ht20 = 1;
    config.acquire_csi_ht40 = 1;
    config.acquire_csi_su = 1;
    config.acquire_csi_mu = 1;
    config.acquire_csi_dcm = 1;
    config.acquire_csi_beamformed = 1;
    config.lltf_bit_mode = 1;

    ESP_ERROR_CHECK(esp_wifi_set_csi_config(&config));
    ESP_ERROR_CHECK(esp_wifi_set_csi(true));
    return ESP_OK;
}

void csi_capture_set_source(const uint8_t bssid[6])
{
    portENTER_CRITICAL(&s_session_mux);
    memcpy(s_emitter_bssid, bssid, sizeof(s_emitter_bssid));
    portEXIT_CRITICAL(&s_session_mux);
}

// Return counters and the measured clock-selection information for STAT frames.
csi_capture_stats_t csi_capture_get_stats(void)
{
    return (csi_capture_stats_t){
        .callbacks_received = s_callbacks_received,
        .wrong_mac = s_wrong_mac,
        .wrong_len = s_wrong_len,
        .queued = s_queued,
        .queue_full = s_queue_full,
        .alloc_fail = s_alloc_fail,
        .pool_exhausted = s_pool_exhausted,
        .heap_free_start = s_heap_free_start,
        .timestamp_source = s_use_rx_timestamp ? 1u : 0u,
        .timer_jitter_us = s_jitter_samples > 1 ? (uint32_t)(s_timer_jitter / (s_jitter_samples - 1)) : 0,
        .rx_jitter_us = s_jitter_samples > 1 ? (uint32_t)(s_rx_jitter / (s_jitter_samples - 1)) : 0,
    };
}

// Access a pool packet only for a valid slot index.
const csi_packet_t *csi_capture_packet(uint8_t slot) { return slot < CSI_POOL_SLOTS ? &s_pool[slot] : NULL; }

// Make a transmitted slot available to a future CSI callback.
void csi_capture_release(uint8_t slot)
{
    if (slot < CSI_POOL_SLOTS)
        xQueueSend(s_free_slots, &slot, 0);
}

void csi_capture_pause(void)
{
    portENTER_CRITICAL(&s_session_mux);
    s_session_enabled = false;
    portEXIT_CRITICAL(&s_session_mux);
    while (s_callbacks_active != 0) vTaskDelay(1);
}

void csi_capture_resume(void)
{
    portENTER_CRITICAL(&s_session_mux);
    s_session_enabled = true;
    portEXIT_CRITICAL(&s_session_mux);
}

void csi_capture_reset_session(void)
{
    s_callbacks_received = s_wrong_mac = s_wrong_len = s_queued = 0;
    s_queue_full = s_alloc_fail = s_pool_exhausted = s_sequence = 0;
    s_timestamp_measured = false;
    s_use_rx_timestamp = false;
    s_previous_rx_timestamp = 0;
    s_extended_rx_timestamp = 0;
    s_previous_timer_timestamp = 0;
    s_timer_jitter = s_rx_jitter = 0;
    s_jitter_samples = 0;
}
