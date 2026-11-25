#pragma once

#include "esp_err.h"
#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"
#include <stdint.h>
#include "tasks/csi_packet.h"

// Counters and timing measurements exported to the diagnostics formatter.
typedef struct
{
    uint32_t callbacks_received; // All driver callbacks, before BSSID/type/length filters.
    uint32_t wrong_mac;          // Packets rejected by MAC filtering.
    uint32_t wrong_len;           // Packets rejected by length filtering.
    uint32_t queued;              // Packets handed to the telemetry queue.
    uint32_t queue_full;          // Packets dropped because the queue was full.
    uint32_t alloc_fail;          // Allocation failures reserved for diagnostics.
    uint32_t pool_exhausted;      // Packets dropped because the static pool was empty.
    uint32_t heap_free_start;     // Free heap measured when capture started.
    uint32_t timestamp_source;    // 0 for ESP timer, 1 for the Wi-Fi RX clock.
    uint32_t timer_jitter_us;     // Mean ESP timer interval error.
    uint32_t rx_jitter_us;        // Mean Wi-Fi RX interval error.
} csi_capture_stats_t;

// Configure CSI reception and connect accepted packets to the telemetry queue.
esp_err_t csi_capture_start(QueueHandle_t csi_queue, const uint8_t emitter_bssid[6]); // Queue and source BSSID.

// Accept CSI from another access point (after a reconnection to a different BSSID).
void csi_capture_set_source(const uint8_t bssid[6]);

// Return a snapshot of capture, filtering, queue, pool, and timing counters.
csi_capture_stats_t csi_capture_get_stats(void);

// Resolve a queued pool-slot index to its captured packet.
const csi_packet_t *csi_capture_packet(uint8_t slot); // Pool slot index to resolve.

// Return a pool slot after telemetry has finished transmitting its packet.
void csi_capture_release(uint8_t slot); // Pool slot index to return.

// Session gate and reset are called by telemetry task context, never from ISR.
void csi_capture_pause(void);
void csi_capture_resume(void);
void csi_capture_reset_session(void);
