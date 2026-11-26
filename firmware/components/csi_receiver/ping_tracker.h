#pragma once

// Bookkeeping for echo requests sent without waiting for their replies: which requests are
// still unanswered, which reply is the first one for its request, and which requests have
// timed out. Pure C with no hidden state, so tests/test_ping_tracker.py compiles it on the
// host. traffic_generator.c uses it from the lwIP thread only.

#include <stdbool.h>
#include <stdint.h>

// Requests that can be unanswered at the same time. With the defaults (one ping every
// 10 ms, 30 ms timeout) at most 4 are. A request whose slot is needed again before it
// timed out is counted as a timeout then.
#define PING_TRACKER_SLOTS 64

typedef struct
{
    int64_t sent_us[PING_TRACKER_SLOTS];       // Send time of the request in each slot.
    uint16_t seq[PING_TRACKER_SLOTS];          // Sequence number of the request in each slot.
    bool pending[PING_TRACKER_SLOTS];          // The request in the slot has no reply yet.
} ping_tracker_t;

// Forget every request.
void ping_tracker_reset(ping_tracker_t *tracker);

// Record a request sent at now_us. Returns the number of requests given up to make room
// (0 or 1): each counts as a timeout.
uint32_t ping_tracker_sent(ping_tracker_t *tracker, uint16_t seq, int64_t now_us);

// Record a reply. True for the first reply to a request still pending; false for a late
// reply (after its timeout), a duplicate, or a sequence number never sent.
bool ping_tracker_reply(ping_tracker_t *tracker, uint16_t seq);

// Drop the requests unanswered for at least timeout_us and return how many there were.
uint32_t ping_tracker_expire(ping_tracker_t *tracker, int64_t now_us, int64_t timeout_us);
