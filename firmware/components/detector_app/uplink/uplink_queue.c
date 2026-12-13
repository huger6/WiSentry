#include "uplink_queue.h"

#include <string.h>

void uplink_queue_init(uplink_queue_t *queue)
{
    memset(queue, 0, sizeof(*queue));
}

static void remove_at(uplink_queue_t *queue, uint8_t index)
{
    memmove(&queue->entries[index], &queue->entries[index + 1],
            (size_t)(queue->count - index - 1) * sizeof(uplink_entry_t));
    --queue->count;
}

bool uplink_queue_push(uplink_queue_t *queue, const uplink_entry_t *entry, uplink_entry_t *evicted)
{
    bool evicting = queue->count == UPLINK_QUEUE_CAPACITY; // No room left.
    if (evicting) {
        uint8_t victim = 0;                    // Oldest entry by default...
        for (uint8_t i = 0; i < queue->count; ++i) {
            if (queue->entries[i].stage == UPLINK_STAGE_ASSESSED) {
                victim = i;                    // ...but the oldest `assessed` goes first.
                break;
            }
        }
        if (evicted)
            *evicted = queue->entries[victim];
        remove_at(queue, victim);
        ++queue->evicted;
    }
    queue->entries[queue->count++] = *entry;
    return evicting;
}

uplink_entry_t *uplink_queue_front(uplink_queue_t *queue)
{
    return queue->count ? &queue->entries[0] : NULL;
}

void uplink_queue_pop(uplink_queue_t *queue)
{
    if (queue->count)
        remove_at(queue, 0);
}

uint32_t uplink_entry_age_ms(const uplink_entry_t *entry, int64_t now_us)
{
    int64_t elapsed_ms = now_us > entry->detected_us ? (now_us - entry->detected_us) / 1000 : 0;
    uint64_t age = (uint64_t)elapsed_ms + entry->age_offset_ms; // Lower bound after a reboot.
    return age > UINT32_MAX ? UINT32_MAX : (uint32_t)age;
}
