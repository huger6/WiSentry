#pragma once

// Message formats and delivery rules of the backend contract (docs/backend_api.md): JSON
// bodies of POST /v1/events and POST /v1/heartbeat, HTTP status classification, retry
// delays and the heartbeat response. Pure C with no ESP-IDF headers, so the host tests
// (tests/test_uplink.py) check it against the contract and the mock backend.

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#define UPLINK_SCHEMA 1
#define UPLINK_BODY_MAX 1024                   // The contract caps bodies at 1 KB.
#define UPLINK_EVENT_ID_MAX 64                 // "<device_id>-<boot>-<sequence>" plus NUL.
#define UPLINK_RETRY_FIRST_MS 2000u            // First retry delay.
#define UPLINK_RETRY_MAX_MS 300000u            // Longest retry delay (also caps Retry-After).
#define UPLINK_AUTH_RETRY_MS 900000u           // 401/403: retry every 15 minutes.

typedef enum {
    UPLINK_STAGE_DETECTED = 0,
    UPLINK_STAGE_ASSESSED = 1,
} uplink_stage_t;

typedef enum {
    UPLINK_SEVERITY_PENDING = 0,               // Only with UPLINK_STAGE_DETECTED.
    UPLINK_SEVERITY_UNKNOWN = 1,
    UPLINK_SEVERITY_RECOVERED = 2,
    UPLINK_SEVERITY_NO_RECOVERY = 3,
} uplink_severity_t;

// Heartbeat `warnings` bits.
enum {
    UPLINK_WARN_CHANNEL_MISMATCH = 1u << 0,
    UPLINK_WARN_BANDWIDTH_MISMATCH = 1u << 1,
    UPLINK_WARN_LOW_CSI_RATE = 1u << 2,
    UPLINK_WARN_QUEUE_FULL = 1u << 3,
};

typedef struct {
    const char *device_id;                     // "wisentry-<12 hex>".
    uint32_t boot;                             // Boot counter at detection.
    uint32_t sequence;                         // Event number within that boot (from 1).
    uplink_stage_t stage;                      // detected or assessed.
    uplink_severity_t severity;                // pending for detected.
    uint32_t age_ms;                           // Time since the detection, at this attempt.
    const char *room_id;                       // From provisioning.
    const char *room_name;                     // UTF-8, escaped here.
    uint16_t probability_permille;             // Highest window probability, 0-1000.
    const char *model_id;                      // Package that raised the alarm.
    const char *model_hash;                    // First 8 bytes of its SHA-256, hex.
    const char *firmware;                      // Firmware version.
} uplink_event_fields_t;

typedef struct {
    const char *device_id;
    const char *firmware;
    uint32_t boot_count;
    uint32_t uptime_s;
    const char *reset_reason;                  // power_on, software, panic, watchdog, brownout, other.
    const char *state;                         // provisioning, warming_up, detecting, no_model, model_incompatible.
    const char *room_id;
    int8_t rssi;                               // dBm.
    uint8_t wifi_channel;
    uint16_t csi_rate_dhz;                     // CSI frames per second, times 10.
    const char *model_id;                      // Empty without a model.
    const char *model_hash;
    const char *model_source;                  // default, uploaded, none.
    const char *model_status;                  // ok, incompatible, none.
    uint32_t warnings;                         // UPLINK_WARN_* bits.
    uint32_t pending_events;                   // Messages waiting in the queue.
    const char *last_error;                    // Empty after a successful request.
    uint32_t free_heap;                        // Bytes.
} uplink_heartbeat_fields_t;

typedef enum {
    UPLINK_DELIVERED = 0,                      // 2xx.
    UPLINK_RETRY = 1,                          // Transport error, 408, 429, 5xx: back off and retry.
    UPLINK_AUTH_RETRY = 2,                     // 401, 403: keep the message, retry every 15 minutes.
    UPLINK_DROP = 3,                           // Other 4xx: permanent, drop the message.
} uplink_outcome_t;

// "<device_id>-<boot>-<sequence>". Returns the length, or 0 if it does not fit.
size_t uplink_format_event_id(char *out, size_t capacity, const char *device_id, uint32_t boot, uint32_t sequence);

// JSON bodies. Return the length written (without the NUL), or -1 if it does not fit.
int uplink_format_event(char *out, size_t capacity, const uplink_event_fields_t *fields);
int uplink_format_heartbeat(char *out, size_t capacity, const uplink_heartbeat_fields_t *fields);

// Classify an HTTP status; 0 or a negative value means no response (transport error).
uplink_outcome_t uplink_classify(int http_status);

// Delay before the next attempt. `attempt` counts failed attempts so far (1 after the
// first failure); `retry_after_s` is the Retry-After header (0 if absent); `random_value`
// is any 32-bit random number for the +/-20 % jitter.
uint32_t uplink_retry_delay_ms(uplink_outcome_t outcome, uint32_t attempt, uint32_t retry_after_s,
                               uint32_t random_value);

// The optional "heartbeat_interval_s" of a heartbeat response: the value clamped to
// 60-3600 s, or 0 when absent or malformed.
uint32_t uplink_parse_heartbeat_interval(const char *body, size_t length);
