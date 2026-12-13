#pragma once

// FIFO of event messages waiting for delivery (docs/backend_api.md, "Responses and
// retries"). When full, a new message evicts the oldest `assessed` message, or else the
// oldest `detected` one. Pure C (tested on the host); the ESP glue in uplink.c adds the
// lock and the NVS persistence.

#include <stdbool.h>
#include <stdint.h>
#include "uplink_messages.h"

#define UPLINK_QUEUE_CAPACITY 16

typedef struct {
    uint8_t stage;                             // uplink_stage_t.
    uint8_t severity;                          // uplink_severity_t.
    uint16_t probability_permille;             // Highest window probability.
    uint32_t boot;                             // Boot counter at detection.
    uint32_t sequence;                         // Event number within that boot.
    int64_t detected_us;                       // esp_timer time of the detection in this boot.
    uint32_t age_offset_ms;                    // Age already accumulated before a reboot (restored entries).
    uint32_t attempts;                         // Failed attempts so far.
    int64_t next_attempt_us;                   // Do not send before this esp_timer time.
    int8_t nvs_slot;                           // Persisted copy, or -1.
} uplink_entry_t;

typedef struct {
    uplink_entry_t entries[UPLINK_QUEUE_CAPACITY]; // entries[0] is the oldest.
    uint8_t count;                             // Entries in use.
    uint32_t evicted;                          // Messages dropped because the queue was full.
} uplink_queue_t;

void uplink_queue_init(uplink_queue_t *queue);

// Append `entry`. When the queue is full, first evicts one entry (copied to *evicted when
// not NULL) and returns true; returns false when nothing had to be evicted.
bool uplink_queue_push(uplink_queue_t *queue, const uplink_entry_t *entry, uplink_entry_t *evicted);

// Oldest entry, or NULL when empty.
uplink_entry_t *uplink_queue_front(uplink_queue_t *queue);

// Remove the oldest entry.
void uplink_queue_pop(uplink_queue_t *queue);

// Age in milliseconds of an entry at esp_timer time `now_us`.
uint32_t uplink_entry_age_ms(const uplink_entry_t *entry, int64_t now_us);
