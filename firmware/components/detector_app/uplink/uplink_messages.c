#include "uplink_messages.h"

#include <stdarg.h>
#include <stdio.h>
#include <string.h>

typedef struct {
    char *out;                                 // Destination buffer.
    size_t capacity;                           // Buffer size, NUL included.
    size_t length;                             // Characters written so far.
    bool overflow;                             // Something did not fit.
} writer_t;

static void put_char(writer_t *w, char c)
{
    if (w->length + 1 >= w->capacity) {
        w->overflow = true;
        return;
    }
    w->out[w->length++] = c;
    w->out[w->length] = '\0';
}

static void put_raw(writer_t *w, const char *text)
{
    for (; *text; ++text)
        put_char(w, *text);
}

static void put_format(writer_t *w, const char *format, ...)
{
    char buffer[48];                           // Enough for any number written here.
    va_list args;
    va_start(args, format);
    int needed = vsnprintf(buffer, sizeof(buffer), format, args);
    va_end(args);
    if (needed < 0 || (size_t)needed >= sizeof(buffer)) {
        w->overflow = true;
        return;
    }
    put_raw(w, buffer);
}

// A JSON string: quotes, backslashes and control characters escaped, UTF-8 kept as is.
static void put_string(writer_t *w, const char *text)
{
    static const char hex[] = "0123456789abcdef"; // For \u00XX escapes.
    put_char(w, '"');
    for (const unsigned char *p = (const unsigned char *)(text ? text : ""); *p; ++p) {
        if (*p == '"' || *p == '\\') {
            put_char(w, '\\');
            put_char(w, (char)*p);
        } else if (*p < 0x20) {
            put_raw(w, "\\u00");
            put_char(w, hex[*p >> 4]);
            put_char(w, hex[*p & 0x0F]);
        } else {
            put_char(w, (char)*p);
        }
    }
    put_char(w, '"');
}

static void put_key(writer_t *w, const char *key, bool first)
{
    if (!first)
        put_char(w, ',');
    put_string(w, key);
    put_char(w, ':');
}

static int finish(writer_t *w)
{
    return w->overflow ? -1 : (int)w->length;
}

size_t uplink_format_event_id(char *out, size_t capacity, const char *device_id, uint32_t boot, uint32_t sequence)
{
    int needed = snprintf(out, capacity, "%s-%lu-%lu", device_id ? device_id : "", (unsigned long)boot,
                          (unsigned long)sequence);
    return (needed < 0 || (size_t)needed >= capacity) ? 0 : (size_t)needed;
}

static const char *severity_name(uplink_severity_t severity)
{
    switch (severity) {
    case UPLINK_SEVERITY_PENDING: return "pending";
    case UPLINK_SEVERITY_RECOVERED: return "recovered";
    case UPLINK_SEVERITY_NO_RECOVERY: return "no_recovery";
    default: return "unknown";
    }
}

int uplink_format_event(char *out, size_t capacity, const uplink_event_fields_t *f)
{
    writer_t w = { out, capacity, 0, capacity == 0 }; // Output state.
    if (capacity)
        out[0] = '\0';
    char event_id[UPLINK_EVENT_ID_MAX];        // Idempotency key.
    if (uplink_format_event_id(event_id, sizeof(event_id), f->device_id, f->boot, f->sequence) == 0)
        return -1;
    uint16_t permille = f->probability_permille > 1000 ? 1000 : f->probability_permille;
    put_char(&w, '{');
    put_key(&w, "schema", true);
    put_format(&w, "%d", UPLINK_SCHEMA);
    put_key(&w, "device_id", false);
    put_string(&w, f->device_id);
    put_key(&w, "event_id", false);
    put_string(&w, event_id);
    put_key(&w, "stage", false);
    put_string(&w, f->stage == UPLINK_STAGE_DETECTED ? "detected" : "assessed");
    put_key(&w, "type", false);
    put_string(&w, "possible_fall");
    put_key(&w, "severity", false);
    put_string(&w, severity_name(f->severity));
    put_key(&w, "age_ms", false);
    put_format(&w, "%lu", (unsigned long)f->age_ms);
    put_key(&w, "room_id", false);
    put_string(&w, f->room_id);
    put_key(&w, "room_name", false);
    put_string(&w, f->room_name);
    put_key(&w, "probability", false);
    put_format(&w, "%u.%03u", permille / 1000u, permille % 1000u);
    put_key(&w, "model_id", false);
    put_string(&w, f->model_id);
    put_key(&w, "model_hash", false);
    put_string(&w, f->model_hash);
    put_key(&w, "firmware", false);
    put_string(&w, f->firmware);
    put_char(&w, '}');
    return finish(&w);
}

int uplink_format_heartbeat(char *out, size_t capacity, const uplink_heartbeat_fields_t *f)
{
    static const char *const warning_names[] = { "channel_mismatch", "bandwidth_mismatch", "low_csi_rate",
                                                 "queue_full" };
    writer_t w = { out, capacity, 0, capacity == 0 }; // Output state.
    if (capacity)
        out[0] = '\0';
    put_char(&w, '{');
    put_key(&w, "schema", true);
    put_format(&w, "%d", UPLINK_SCHEMA);
    put_key(&w, "device_id", false);
    put_string(&w, f->device_id);
    put_key(&w, "firmware", false);
    put_string(&w, f->firmware);
    put_key(&w, "boot_count", false);
    put_format(&w, "%lu", (unsigned long)f->boot_count);
    put_key(&w, "uptime_s", false);
    put_format(&w, "%lu", (unsigned long)f->uptime_s);
    put_key(&w, "reset_reason", false);
    put_string(&w, f->reset_reason);
    put_key(&w, "state", false);
    put_string(&w, f->state);
    put_key(&w, "room_id", false);
    put_string(&w, f->room_id);
    put_key(&w, "rssi", false);
    put_format(&w, "%d", (int)f->rssi);
    put_key(&w, "wifi_channel", false);
    put_format(&w, "%u", (unsigned)f->wifi_channel);
    put_key(&w, "csi_rate_hz", false);
    put_format(&w, "%u.%u", (unsigned)(f->csi_rate_dhz / 10u), (unsigned)(f->csi_rate_dhz % 10u));
    put_key(&w, "model_id", false);
    put_string(&w, f->model_id);
    put_key(&w, "model_hash", false);
    put_string(&w, f->model_hash);
    put_key(&w, "model_source", false);
    put_string(&w, f->model_source);
    put_key(&w, "model_status", false);
    put_string(&w, f->model_status);
    put_key(&w, "warnings", false);
    put_char(&w, '[');
    bool first = true;                         // No comma before the first warning.
    for (unsigned i = 0; i < sizeof(warning_names) / sizeof(warning_names[0]); ++i) {
        if (f->warnings & (1u << i)) {
            if (!first)
                put_char(&w, ',');
            put_string(&w, warning_names[i]);
            first = false;
        }
    }
    put_char(&w, ']');
    put_key(&w, "pending_events", false);
    put_format(&w, "%lu", (unsigned long)f->pending_events);
    put_key(&w, "last_error", false);
    put_string(&w, f->last_error);
    put_key(&w, "free_heap", false);
    put_format(&w, "%lu", (unsigned long)f->free_heap);
    put_char(&w, '}');
    return finish(&w);
}

uplink_outcome_t uplink_classify(int http_status)
{
    if (http_status <= 0)
        return UPLINK_RETRY;                   // No response: DNS, connect, TLS or timeout.
    if (http_status >= 200 && http_status < 300)
        return UPLINK_DELIVERED;
    if (http_status == 401 || http_status == 403)
        return UPLINK_AUTH_RETRY;
    if (http_status == 408 || http_status == 429 || http_status >= 500)
        return UPLINK_RETRY;
    if (http_status >= 400)
        return UPLINK_DROP;                    // 400, 404, 409, 413, 422 and other client errors.
    return UPLINK_RETRY;                       // 1xx/3xx should not reach here; try again later.
}

uint32_t uplink_retry_delay_ms(uplink_outcome_t outcome, uint32_t attempt, uint32_t retry_after_s,
                               uint32_t random_value)
{
    if (outcome == UPLINK_AUTH_RETRY)
        return UPLINK_AUTH_RETRY_MS;
    if (outcome != UPLINK_RETRY)
        return 0;
    if (retry_after_s > 0)
        return retry_after_s >= UPLINK_RETRY_MAX_MS / 1000u ? UPLINK_RETRY_MAX_MS : retry_after_s * 1000u;
    uint32_t doublings = attempt > 1 ? attempt - 1 : 0; // 2 s, 4 s, 8 s, ...
    uint32_t base = doublings >= 8 ? UPLINK_RETRY_MAX_MS : UPLINK_RETRY_FIRST_MS << doublings;
    if (base > UPLINK_RETRY_MAX_MS)
        base = UPLINK_RETRY_MAX_MS;
    return (uint32_t)((uint64_t)base * (80u + random_value % 41u) / 100u); // +/-20 % jitter.
}

uint32_t uplink_parse_heartbeat_interval(const char *body, size_t length)
{
    static const char key[] = "\"heartbeat_interval_s\""; // Searched literally.
    size_t key_len = sizeof(key) - 1;          // Without the NUL.
    if (body == NULL)
        return 0;
    for (size_t i = 0; i + key_len <= length; ++i) {
        if (memcmp(body + i, key, key_len) != 0)
            continue;
        size_t p = i + key_len;                // After the key.
        while (p < length && (body[p] == ' ' || body[p] == '\t' || body[p] == '\r' || body[p] == '\n'))
            ++p;
        if (p >= length || body[p] != ':')
            return 0;
        ++p;
        while (p < length && (body[p] == ' ' || body[p] == '\t' || body[p] == '\r' || body[p] == '\n'))
            ++p;
        uint32_t value = 0;                    // Parsed seconds.
        size_t digits = 0;                     // Digits read.
        while (p < length && body[p] >= '0' && body[p] <= '9' && digits < 7) {
            value = value * 10u + (uint32_t)(body[p] - '0');
            ++p;
            ++digits;
        }
        if (digits == 0 || (p < length && body[p] >= '0' && body[p] <= '9'))
            return 0;
        return value < 60u ? 60u : (value > 3600u ? 3600u : value);
    }
    return 0;
}
