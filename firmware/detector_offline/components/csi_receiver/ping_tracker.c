#include "ping_tracker.h"

#include <string.h>

_Static_assert((PING_TRACKER_SLOTS & (PING_TRACKER_SLOTS - 1)) == 0, "PING_TRACKER_SLOTS must be a power of two");

// Slot of a sequence number. Consecutive requests use consecutive slots.
static unsigned slot_of(uint16_t seq)
{
    return seq & (PING_TRACKER_SLOTS - 1u);
}

void ping_tracker_reset(ping_tracker_t *tracker)
{
    memset(tracker, 0, sizeof(*tracker));
}

uint32_t ping_tracker_sent(ping_tracker_t *tracker, uint16_t seq, int64_t now_us)
{
    unsigned slot = slot_of(seq);                  // Slot the new request takes.
    uint32_t given_up = tracker->pending[slot] ? 1u : 0u; // Older request still unanswered there.
    tracker->sent_us[slot] = now_us;
    tracker->seq[slot] = seq;
    tracker->pending[slot] = true;
    return given_up;
}

bool ping_tracker_reply(ping_tracker_t *tracker, uint16_t seq)
{
    unsigned slot = slot_of(seq);                  // Slot the request would occupy.
    if (!tracker->pending[slot] || tracker->seq[slot] != seq)
        return false;
    tracker->pending[slot] = false;
    return true;
}

uint32_t ping_tracker_expire(ping_tracker_t *tracker, int64_t now_us, int64_t timeout_us)
{
    uint32_t expired = 0;                          // Requests dropped by this call.
    for (unsigned slot = 0; slot < PING_TRACKER_SLOTS; ++slot)
    {
        if (tracker->pending[slot] && now_us - tracker->sent_us[slot] >= timeout_us)
        {
            tracker->pending[slot] = false;
            ++expired;
        }
    }
    return expired;
}
