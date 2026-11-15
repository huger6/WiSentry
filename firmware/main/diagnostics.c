#include "esp_timer.h"
#include "tasks/csi_capture.h"
#include "tasks/telemetry.h"
#include "traffic_generator.h"
#include "diagnostics.h"
#include <string.h>
#if CONFIG_CSI_FRAME_DIAGNOSTICS
#include <inttypes.h>
#include <stdarg.h>
#include <stdio.h>
#include "esp_log.h"
#endif

#if CONFIG_CSI_FRAME_DIAGNOSTICS
#define CSI_DIAG_HISTOGRAM_SLOTS 8
#define CSI_DIAG_LOG_LINE_SIZE TELEMETRY_LOG_LINE_SIZE
#define CSI_DIAG_LOG_PREFIX_BUDGET 32

typedef struct {
    volatile uint32_t keys[CSI_DIAG_HISTOGRAM_SLOTS];
    volatile uint32_t counts[CSI_DIAG_HISTOGRAM_SLOTS];
    volatile uint32_t used;
    volatile uint32_t other_count;
} csi_diag_histogram_t;

static const char *TAG = "csi_diag";
static csi_diag_histogram_t s_histogram_a;
static csi_diag_histogram_t s_histogram_b;
static csi_diag_histogram_t s_histogram_c;
static volatile uint32_t s_hdr_null;
static volatile uint32_t s_retry;
static volatile uint32_t s_payload_null;
static volatile uint32_t s_type_rejected;

void diagnostics_reset_csi_histograms(void)
{
    memset(&s_histogram_a, 0, sizeof(s_histogram_a));
    memset(&s_histogram_b, 0, sizeof(s_histogram_b));
    memset(&s_histogram_c, 0, sizeof(s_histogram_c));
    s_hdr_null = s_retry = s_payload_null = s_type_rejected = 0;
}

// telemetry_vprintf() stores the entire ESP_LOG line in this configured size.
// Bound each emitted message, including a conservative logger-prefix budget.
#define CSI_DIAG_A_TEXT_MAX (sizeof("csi_diag A") - 1 + \
    CSI_DIAG_HISTOGRAM_SLOTS * (sizeof(" t3s15=4294967295") - 1) + \
    (sizeof(" other=4294967295") - 1) + \
    (sizeof(" hdr_null=4294967295 retry=4294967295") - 1) + \
    (sizeof(" type_rejected=4294967295") - 1))
#define CSI_DIAG_B_TEXT_MAX (sizeof("csi_diag B") - 1 + \
    CSI_DIAG_HISTOGRAM_SLOTS * (sizeof(" r31b15=4294967295") - 1) + \
    (sizeof(" other=4294967295") - 1))
#define CSI_DIAG_C_TEXT_MAX (sizeof("csi_diag C") - 1 + \
    CSI_DIAG_HISTOGRAM_SLOTS * (sizeof(" l65535=4294967295") - 1) + \
    (sizeof(" other=4294967295 payload_null=4294967295") - 1))
_Static_assert(CSI_DIAG_A_TEXT_MAX + CSI_DIAG_LOG_PREFIX_BUDGET < CSI_DIAG_LOG_LINE_SIZE,
               "CSI diagnostic A log could be truncated by telemetry_vprintf");
_Static_assert(CSI_DIAG_B_TEXT_MAX + CSI_DIAG_LOG_PREFIX_BUDGET < CSI_DIAG_LOG_LINE_SIZE,
               "CSI diagnostic B log could be truncated by telemetry_vprintf");
_Static_assert(CSI_DIAG_C_TEXT_MAX + CSI_DIAG_LOG_PREFIX_BUDGET < CSI_DIAG_LOG_LINE_SIZE,
               "CSI diagnostic C log could be truncated by telemetry_vprintf");

// Only the serialized Wi-Fi callback writes these tables. The telemetry task
// takes lock-free, approximate snapshots; any concurrent increment appears in
// the next cumulative line if it misses the current snapshot.
static void histogram_add(csi_diag_histogram_t *histogram, uint32_t key)
{
    uint32_t used = histogram->used;
    for (uint32_t index = 0; index < used; ++index)
    {
        if (histogram->keys[index] == key)
        {
            ++histogram->counts[index];
            return;
        }
    }
    if (used < CSI_DIAG_HISTOGRAM_SLOTS)
    {
        histogram->keys[used] = key;
        histogram->counts[used] = 1;
        histogram->used = used + 1;
    }
    else
    {
        ++histogram->other_count;
    }
}

void diagnostics_record_csi_frame(bool hdr_valid, uint8_t type_subtype,
                                  bool retry, uint8_t rate,
                                  uint8_t cur_bb_format, uint16_t payload_len,
                                  bool payload_null, bool type_rejected)
{
    if (hdr_valid)
        histogram_add(&s_histogram_a, type_subtype);
    else
        ++s_hdr_null;
    if (retry)
        ++s_retry;
    histogram_add(&s_histogram_b, ((uint32_t)rate << 4) | cur_bb_format);
    histogram_add(&s_histogram_c, payload_len);
    if (payload_null)
        ++s_payload_null;
    if (type_rejected)
        ++s_type_rejected;
}

static bool append_format(char *line, size_t capacity, size_t *length,
                          const char *format, ...)
{
    if (*length >= capacity)
        return false;
    va_list args;
    va_start(args, format);
    int written = vsnprintf(line + *length, capacity - *length, format, args);
    va_end(args);
    if (written < 0 || (size_t)written >= capacity - *length)
        return false;
    *length += (size_t)written;
    return true;
}

static void log_histogram_a(void)
{
    char line[CSI_DIAG_LOG_LINE_SIZE];
    size_t length = 0;
    bool valid = append_format(line, sizeof(line), &length, "csi_diag A");
    uint32_t used = s_histogram_a.used;
    for (uint32_t index = 0; valid && index < used; ++index)
    {
        uint32_t count = s_histogram_a.counts[index];
        uint32_t key = s_histogram_a.keys[index];
        if (count != 0)
            valid = append_format(line, sizeof(line), &length,
                                  " t%us%u=%" PRIu32, key >> 4, key & 0x0F, count);
    }
    uint32_t other = s_histogram_a.other_count;
    if (valid && other != 0)
        valid = append_format(line, sizeof(line), &length, " other=%" PRIu32, other);
    if (valid)
        valid = append_format(line, sizeof(line), &length,
                              " hdr_null=%" PRIu32 " retry=%" PRIu32,
                              s_hdr_null, s_retry);
    if (valid)
        valid = append_format(line, sizeof(line), &length,
                              " type_rejected=%" PRIu32, s_type_rejected);
    if (valid)
        ESP_LOGW(TAG, "%s", line);
}

static void log_histogram_b(void)
{
    char line[CSI_DIAG_LOG_LINE_SIZE];
    size_t length = 0;
    bool valid = append_format(line, sizeof(line), &length, "csi_diag B");
    uint32_t used = s_histogram_b.used;
    for (uint32_t index = 0; valid && index < used; ++index)
    {
        uint32_t count = s_histogram_b.counts[index];
        uint32_t key = s_histogram_b.keys[index];
        if (count != 0)
            valid = append_format(line, sizeof(line), &length,
                                  " r%ub%u=%" PRIu32, key >> 4, key & 0x0F, count);
    }
    uint32_t other = s_histogram_b.other_count;
    if (valid && other != 0)
        valid = append_format(line, sizeof(line), &length, " other=%" PRIu32, other);
    if (valid)
        ESP_LOGW(TAG, "%s", line);
}

static void log_histogram_c(void)
{
    char line[CSI_DIAG_LOG_LINE_SIZE];
    size_t length = 0;
    bool valid = append_format(line, sizeof(line), &length, "csi_diag C");
    uint32_t used = s_histogram_c.used;
    for (uint32_t index = 0; valid && index < used; ++index)
    {
        uint32_t count = s_histogram_c.counts[index];
        uint32_t key = s_histogram_c.keys[index];
        if (count != 0)
            valid = append_format(line, sizeof(line), &length,
                                  " l%" PRIu32 "=%" PRIu32, key, count);
    }
    uint32_t other = s_histogram_c.other_count;
    if (valid && other != 0)
        valid = append_format(line, sizeof(line), &length, " other=%" PRIu32, other);
    if (valid)
        valid = append_format(line, sizeof(line), &length,
                              " payload_null=%" PRIu32, s_payload_null);
    if (valid)
        ESP_LOGW(TAG, "%s", line);
}

void diagnostics_log_csi_histograms(void)
{
    log_histogram_a();
    log_histogram_b();
    log_histogram_c();
}
#endif

// Combine CSI, traffic, transport, timing, and memory counters into the
// fixed-order payload expected by the host protocol decoder.
void diagnostics_format_stats(uint32_t out[14], uint32_t tx_drops)
{
    csi_capture_stats_t csi=csi_capture_get_stats();       // Snapshot of CSI capture counters.
    traffic_generator_stats_t traffic=traffic_generator_get_stats();
    out[0]=(uint32_t)esp_timer_get_time(); out[1]=csi.callbacks_received;
    out[2]=csi.wrong_mac; out[3]=csi.wrong_len; out[4]=csi.queued;
    out[5]=csi.queue_full; out[6]=csi.pool_exhausted;
    out[7]=traffic.replies; out[8]=traffic.timeouts; out[9]=tx_drops;
    out[10]=csi.timestamp_source; out[11]=csi.timer_jitter_us; out[12]=csi.rx_jitter_us;
    out[13]=csi.heap_free_start;
}
