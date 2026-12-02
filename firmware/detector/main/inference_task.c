#include "inference_task.h"

#include "sdkconfig.h"

#if CONFIG_WISENTRY_INFERENCE_ENABLE

#include <inttypes.h>
#include <string.h>
#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"
#include "freertos/task.h"
#include "esp_heap_caps.h"
#include "esp_log.h"
#include "esp_system.h"
#include "esp_timer.h"
#include "fall_detector.h"
#include "model_store.h"
#include "tasks/csi_capture.h"
#include "uplink.h"
#include "lora_manager.h"

// Pings delayed by the detector's GRU windows become CSI gaps (see PING_TASK_PRIORITY help).
_Static_assert(CONFIG_PING_TASK_PRIORITY > CONFIG_WISENTRY_INFERENCE_TASK_PRIORITY,
               "PING_TASK_PRIORITY must be above WISENTRY_INFERENCE_TASK_PRIORITY");

static const char *TAG = "inference";         // ESP-IDF log tag for this module.

// One CSI frame copied out of the capture pool, so pool slots return to capture at once.
typedef struct {
    uint64_t t_us;                            // Device timestamp of the frame.
    uint16_t len;                             // CSI bytes in `csi`.
    int8_t csi[CONFIG_WISENTRY_INFERENCE_MAX_CSI_LEN]; // Signed I/Q bytes.
} inference_frame_t;

typedef struct {
    uint32_t windows;                         // Windows timed.
    uint32_t window_us_min;                   // Fastest window: compute time without preemption.
    uint32_t window_us_avg;                   // Mean GRU time per window.
    uint32_t window_us_max;                   // Slowest window.
    uint32_t sample_us_avg;                   // Mean front-end time per sample.
} benchmark_t;

typedef struct {
    uint32_t frames;                          // Frames processed in the period.
    uint64_t busy_us;                         // Time spent in fall_detector_push.
    uint32_t push_max_us;                     // Slowest push (a window plus one sample).
    uint64_t window_us;                       // Time of the pushes that ran a window.
    uint32_t windows;                         // Pushes that ran a window.
} period_stats_t;

static QueueHandle_t s_frames;                // Copied frames (collector builds), or NULL.
static QueueHandle_t s_slots;                 // Capture pool slot indices (production builds), or NULL.
static model_store_model_t s_model;           // Loaded package.
static fall_detector_t s_detector;            // Detector state (buffers live in s_arena).
static uint8_t *s_arena;                      // Detector arena, allocated once.
static size_t s_arena_size;                   // Arena bytes.
static bool s_enabled;                        // A model is loaded and the task exists.
static volatile bool s_running;               // The task accepts frames (after the benchmark).
static volatile uint32_t s_dropped;           // Frames lost because the queue was full.
static volatile uint32_t s_oversize;          // Frames longer than CONFIG_WISENTRY_INFERENCE_MAX_CSI_LEN.
static benchmark_t s_benchmark[2];            // Indexed by fall_mode_t.
static volatile int64_t s_last_window_us;     // esp_timer time of the last evaluated window.
static volatile uint16_t s_rate_dhz;          // Frames per second x10 over the last statistics period.
static volatile bool s_incompatible;          // Most frames of the last period had the wrong length.

// Alarms waiting for their severity, to send the `assessed` message with the same event ID.
typedef struct {
    uint64_t alarm_t_us;                      // Alarm time in the frame time base (key).
    int64_t detected_us;                      // esp_timer time of the detection.
    uint32_t sequence;                        // Event number from the uplink (0 = not sent).
    uint16_t probability_permille;            // Highest window probability.
} pending_alarm_t;
static pending_alarm_t s_pending[FALL_MAX_SEVERITY_TRACKERS + 2]; // Recent alarms (ring).
static uint8_t s_pending_next;                // Next ring slot.

bool inference_enabled(void) { return s_enabled; }

void inference_feed(const csi_packet_t *packet)
{
    if (!s_running || packet == NULL || s_frames == NULL)
        return;
    if (packet->len > CONFIG_WISENTRY_INFERENCE_MAX_CSI_LEN) {
        ++s_oversize;
        return;
    }
    inference_frame_t frame;                  // Copied by the queue.
    frame.t_us = packet->timestamp_us;
    frame.len = packet->len;
    memcpy(frame.csi, packet->csi_data, packet->len);
    if (xQueueSend(s_frames, &frame, 0) != pdTRUE)
        ++s_dropped;
}

static const char *severity_name(fall_severity_t severity)
{
    switch (severity) {
    case FALL_SEVERITY_RECOVERED: return "recovered";
    case FALL_SEVERITY_NO_RECOVERY: return "no_recovery";
    default: return "unknown";
    }
}

static void on_window(void *context, uint64_t t_us, float logit, bool gated)
{
    (void)context;
    (void)t_us;
    (void)logit;
    if (!gated)
        s_last_window_us = esp_timer_get_time();
}

static void on_alarm(void *context, uint64_t t_us, float probability)
{
    (void)context;
    int64_t detected_us = esp_timer_get_time(); // Detection time for the message's age.
    uint16_t permille = (uint16_t)(probability * 1000.0f + 0.5f);
    uint32_t sequence = uplink_report_detected(permille, detected_us);
#if CONFIG_WISENTRY_LORA_ENABLE
    (void)lora_manager_enqueue_fall(CONFIG_WISENTRY_LORA_ROOM_ID,
                                    lora_payload_confidence_percent(probability));
#endif
    s_pending[s_pending_next] = (pending_alarm_t){ t_us, detected_us, sequence, permille };
    s_pending_next = (uint8_t)((s_pending_next + 1u) % (sizeof(s_pending) / sizeof(s_pending[0])));
    ESP_LOGW(TAG, "ALARM t_us=%" PRIu64 " p=%u/1000 event=%" PRIu32, t_us, (unsigned)permille, sequence);
}

static void on_severity(void *context, uint64_t alarm_t_us, fall_severity_t severity, uint32_t samples)
{
    (void)context;
    ESP_LOGW(TAG, "SEVERITY alarm_t_us=%" PRIu64 " severity=%s samples=%" PRIu32,
             alarm_t_us, severity_name(severity), samples);
    static const uplink_severity_t mapping[] = { UPLINK_SEVERITY_UNKNOWN, UPLINK_SEVERITY_RECOVERED,
                                                 UPLINK_SEVERITY_NO_RECOVERY }; // By fall_severity_t.
    for (size_t i = 0; i < sizeof(s_pending) / sizeof(s_pending[0]); ++i) {
        pending_alarm_t *alarm = &s_pending[i];
        if (alarm->sequence != 0 && alarm->alarm_t_us == alarm_t_us) {
            uplink_report_assessed(alarm->sequence, alarm->detected_us, alarm->probability_permille,
                                   mapping[severity]);
            alarm->sequence = 0;
            return;
        }
    }
}

void inference_get_status(inference_status_t *status)
{
    memset(status, 0, sizeof(*status));
    status->model_id = "";
    status->model_hash = "";
    status->model_source = "none";
    if (!s_enabled)
        return;
    status->enabled = true;
    status->detecting = s_last_window_us != 0 && esp_timer_get_time() - s_last_window_us < 2000000;
    status->incompatible = s_incompatible;
    status->csi_rate_dhz = s_rate_dhz;
    status->model_band = s_model.package.wifi_band;
    status->model_wifi_channel = s_model.package.wifi_channel;
    status->model_id = s_model.package.model_id;
    status->model_hash = s_model.hash;
    status->model_source = model_store_source_name(s_model.source);
}

#if CONFIG_WISENTRY_INFERENCE_BENCHMARK
// Deterministic pseudo-random inputs in about [-4, 4] for the benchmark.
static float benchmark_input(uint32_t *state)
{
    *state = *state * 1664525u + 1013904223u;
    return (float)((int32_t)(*state >> 8) - (1 << 23)) / (float)(1 << 21);
}

// Time the network alone (front end per sample, GRU per window) in one engine.
static void run_benchmark(fall_mode_t mode, uint32_t windows, benchmark_t *result)
{
    const wsm_package_t *package = &s_model.package;
    if (mode == FALL_MODE_FLOAT && !package->has_float)
        return;
    static fall_model_t model;                // Large state: keep it off the stack.
    inference_arena_t sizing = { NULL, 0, 0 }; // Sizing pass.
    fall_model_layout(&model, package, mode, &sizing);
    uint8_t *buffer = heap_caps_malloc(sizing.used, MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT);
    if (buffer == NULL) {
        ESP_LOGW(TAG, "benchmark %s skipped: no %u bytes free", mode == FALL_MODE_INT ? "int" : "float",
                 (unsigned)sizing.used);
        return;
    }
    inference_arena_t arena = { buffer, sizing.used, 0 };
    fall_model_layout(&model, package, mode, &arena);
    fall_model_init(&model, package, mode);

    float x[WSM_MAX_CHANNELS];                // One synthetic sample.
    uint32_t state = 12345u;                  // Pseudo-random generator state.
    uint64_t sample_us = 0;                   // Total front-end time.
    uint64_t window_us = 0;                   // Total GRU time.
    uint32_t samples = 0;                     // Samples pushed.
    uint32_t done = 0;                        // Windows timed.
    uint32_t slowest = 0;                     // Slowest window.
    uint32_t fastest = UINT32_MAX;            // Fastest window.
    while (done < windows) {
        for (uint16_t c = 0; c < package->channels; ++c)
            x[c] = benchmark_input(&state);
        int64_t start = esp_timer_get_time();
        bool ready = fall_model_push(&model, x);
        sample_us += (uint64_t)(esp_timer_get_time() - start);
        ++samples;
        if (ready) {
            start = esp_timer_get_time();
            (void)fall_model_window_logit(&model);
            uint32_t elapsed = (uint32_t)(esp_timer_get_time() - start);
            window_us += elapsed;
            slowest = elapsed > slowest ? elapsed : slowest;
            fastest = elapsed < fastest ? elapsed : fastest;
            ++done;
            vTaskDelay(1);                    // Let the idle task feed the task watchdog.
        } else if (samples % 64 == 0) {
            vTaskDelay(1);
        }
    }
    heap_caps_free(buffer);
    result->windows = done;
    result->window_us_min = fastest;
    result->window_us_avg = (uint32_t)(window_us / done);
    result->window_us_max = slowest;
    result->sample_us_avg = (uint32_t)(sample_us / samples);
}
#endif

static void log_statistics(const period_stats_t *period, int64_t period_us)
{
    const csi_dsp_stats_t *dsp = &s_detector.dsp.stats;
    const fall_detector_stats_t *stats = &s_detector.stats;
    uint32_t busy_permille = period_us > 0 ? (uint32_t)(period->busy_us * 1000u / (uint64_t)period_us) : 0;
    uint32_t window_avg = period->windows ? (uint32_t)(period->window_us / period->windows) : 0;
    csi_capture_stats_t capture = csi_capture_get_stats(); // Losses before the detector (pool, queue).
    ESP_LOGW(TAG, "stats frames=%" PRIu32 " busy=%" PRIu32 ".%" PRIu32 "%% push_max=%" PRIu32 "us window=%" PRIu32
             "us | total windows=%" PRIu32 " gated=%" PRIu32 " alarms=%" PRIu32 " breaks=%" PRIu32
             " rejected=%" PRIu32 " dropped=%" PRIu32 " oversize=%" PRIu32 " capture_lost=%" PRIu32
             " | heap=%" PRIu32 " min=%" PRIu32,
             period->frames, busy_permille / 10, busy_permille % 10, period->push_max_us, window_avg,
             stats->windows, stats->gated, stats->alarms, dsp->breaks, dsp->rejected_length, s_dropped, s_oversize,
             capture.queue_full + capture.pool_exhausted, (uint32_t)esp_get_free_heap_size(),
             (uint32_t)esp_get_minimum_free_heap_size());
    const benchmark_t *ib = &s_benchmark[FALL_MODE_INT];
    const benchmark_t *fb = &s_benchmark[FALL_MODE_FLOAT];
    ESP_LOGW(TAG, "model %s src=%s hash=%s arena=%u | bench window min/avg/max int=%" PRIu32 "/%" PRIu32 "/%" PRIu32
             "us float=%" PRIu32 "/%" PRIu32 "/%" PRIu32 "us | sample int=%" PRIu32 "us float=%" PRIu32 "us",
             s_model.package.model_id, model_store_source_name(s_model.source), s_model.hash, (unsigned)s_arena_size,
             ib->window_us_min, ib->window_us_avg, ib->window_us_max, fb->window_us_min, fb->window_us_avg,
             fb->window_us_max, ib->sample_us_avg, fb->sample_us_avg);
}

// Run the detector on one frame and account for its cost.
static void process_frame(period_stats_t *period, uint64_t t_us, const int8_t *csi, uint16_t len)
{
    uint32_t windows_before = s_detector.stats.windows; // Detects whether this push ran a window.
    int64_t start = esp_timer_get_time();
    fall_detector_push(&s_detector, t_us, csi, len);
    uint32_t elapsed = (uint32_t)(esp_timer_get_time() - start);
    ++period->frames;
    period->busy_us += elapsed;
    period->push_max_us = elapsed > period->push_max_us ? elapsed : period->push_max_us;
    if (s_detector.stats.windows != windows_before) {
        period->window_us += elapsed;
        ++period->windows;
    }
}

// Wait up to 100 ms for the next frame and process it. Returns its timestamp through *t_us.
static bool next_frame(period_stats_t *period, uint64_t *t_us)
{
    if (s_slots != NULL) {
        uint8_t slot;                         // Capture pool slot owned until released.
        if (xQueueReceive(s_slots, &slot, pdMS_TO_TICKS(100)) != pdTRUE)
            return false;
        const csi_packet_t *packet = csi_capture_packet(slot); // Read in place: no copy.
        bool valid = packet != NULL;
        if (valid) {
            process_frame(period, packet->timestamp_us, packet->csi_data, packet->len);
            *t_us = packet->timestamp_us;
        }
        csi_capture_release(slot);
        return valid;
    }
    static inference_frame_t frame;           // Received copy (kept off the stack).
    if (xQueueReceive(s_frames, &frame, pdMS_TO_TICKS(100)) != pdTRUE)
        return false;
    process_frame(period, frame.t_us, frame.csi, frame.len);
    *t_us = frame.t_us;
    return true;
}

static void inference_task(void *argument)
{
    (void)argument;
#if CONFIG_WISENTRY_INFERENCE_BENCHMARK
    run_benchmark(FALL_MODE_INT, CONFIG_WISENTRY_INFERENCE_BENCHMARK_WINDOWS, &s_benchmark[FALL_MODE_INT]);
    run_benchmark(FALL_MODE_FLOAT, CONFIG_WISENTRY_INFERENCE_BENCHMARK_WINDOWS, &s_benchmark[FALL_MODE_FLOAT]);
#endif
    s_running = true;

    period_stats_t period = { 0 };            // Statistics since the last log line.
    int64_t period_us = (int64_t)CONFIG_WISENTRY_INFERENCE_STATS_PERIOD_S * 1000000;
    int64_t period_start = esp_timer_get_time();
    uint64_t last_frame_t = 0;                // Device timestamp of the last frame.
    int64_t last_arrival = 0;                 // esp_timer time when it was processed.
    bool have_frame = false;                  // last_frame_t is valid.
    for (;;) {
        uint64_t frame_t = 0;                 // Timestamp of the frame just processed.
        if (next_frame(&period, &frame_t)) {
            last_frame_t = frame_t;
            last_arrival = esp_timer_get_time();
            have_frame = true;
        }
        int64_t now = esp_timer_get_time();
        // Frame timestamps may come from the Wi-Fi RX clock, which drifts from esp_timer:
        // advance the last frame time by the elapsed esp_timer time instead of using `now`.
        if (have_frame && now > last_arrival)
            fall_detector_tick(&s_detector, last_frame_t + (uint64_t)(now - last_arrival));
        if (now - period_start >= period_us) {
            uint32_t rejected = s_detector.dsp.stats.rejected_length; // Cumulative wrong-length frames.
            static uint32_t rejected_before;  // Value at the previous period.
            s_rate_dhz = (uint16_t)((uint64_t)period.frames * 10000000u / (uint64_t)(now - period_start));
            s_incompatible = period.frames > 0 && 2u * (rejected - rejected_before) > period.frames;
            rejected_before = rejected;
            log_statistics(&period, now - period_start);
            memset(&period, 0, sizeof(period));
            period_start = now;
        }
    }
}

esp_err_t inference_start(QueueHandle_t slot_queue)
{
    esp_err_t err = model_store_load(&s_model);
    if (err != ESP_OK) {
        ESP_LOGW(TAG, "no usable model package (%s): detection off", esp_err_to_name(err));
        return ESP_OK;
    }
    if (s_model.package.csi_len > CONFIG_WISENTRY_INFERENCE_MAX_CSI_LEN) {
        ESP_LOGW(TAG, "model expects %u CSI bytes, above WISENTRY_INFERENCE_MAX_CSI_LEN: detection off",
                 (unsigned)s_model.package.csi_len);
        model_store_release(&s_model);
        return ESP_OK;
    }
    s_arena_size = fall_detector_arena_size(&s_model.package, FALL_MODE_INT);
    s_arena = heap_caps_malloc(s_arena_size, MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT);
    if (s_arena == NULL) {
        model_store_release(&s_model);
        return ESP_ERR_NO_MEM;
    }
    fall_callbacks_t callbacks = { on_window, on_alarm, on_severity, NULL }; // Copied by the detector.
    wsm_status_t status = fall_detector_init(&s_detector, &s_model.package, FALL_MODE_INT, s_arena, s_arena_size,
                                             &callbacks);
    if (status != WSM_OK) {
        ESP_LOGE(TAG, "detector init failed: %s", wsm_status_name(status));
        heap_caps_free(s_arena);
        model_store_release(&s_model);
        return ESP_FAIL;
    }
    s_slots = slot_queue;
    if (s_slots == NULL) {
        s_frames = xQueueCreate(CONFIG_WISENTRY_INFERENCE_QUEUE_LENGTH, sizeof(inference_frame_t));
        if (s_frames == NULL)
            return ESP_ERR_NO_MEM;
    }
    if (xTaskCreate(inference_task, "inference", CONFIG_WISENTRY_INFERENCE_TASK_STACK_SIZE, NULL,
                    CONFIG_WISENTRY_INFERENCE_TASK_PRIORITY, NULL) != pdPASS)
        return ESP_ERR_NO_MEM;
    s_enabled = true;
    ESP_LOGW(TAG, "model %s (%s, sha256 %s...) arena=%u bytes", s_model.package.model_id,
             model_store_source_name(s_model.source), s_model.hash, (unsigned)s_arena_size);
    return ESP_OK;
}

#else // CONFIG_WISENTRY_INFERENCE_ENABLE: capture-only firmware.

esp_err_t inference_start(QueueHandle_t slot_queue) { (void)slot_queue; return ESP_OK; }
bool inference_enabled(void) { return false; }
void inference_feed(const csi_packet_t *packet) { (void)packet; }
void inference_get_status(inference_status_t *status)
{
    *status = (inference_status_t){ .model_id = "", .model_hash = "", .model_source = "none" };
}

#endif
