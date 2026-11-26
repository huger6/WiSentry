// ctypes entry points for tests/test_firmware_inference.py. They drive the pure-C inference
// modules of firmware/components/fall_inference with whole recordings, so one call replaces thousands
// of per-frame ctypes calls. Test-only: this file is never part of the firmware.

#include <math.h>
#include <string.h>

#include "csi_dsp.h"
#include "fall_alarm.h"
#include "fall_detector.h"
#include "fall_model.h"
#include "fixed_math.h"
#include "model_package.h"

static uint64_t g_arena[1u << 17];         // 1 MB, 8-byte aligned scratch for every entry point.

#define HARNESS_INTS 24
#define HARNESS_FLOATS 12

// Parse a package and flatten the fields the tests check. Returns the wsm_status_t.
int32_t harness_parse(const uint8_t *data, uint32_t size, int64_t *ints, float *floats, char *model_id)
{
    wsm_package_t p;                       // Parsed package.
    wsm_status_t status = wsm_parse(data, size, &p);
    if (status != WSM_OK)
        return (int32_t)status;
    int64_t values[HARNESS_INTS] = {
        p.csi_len, p.channels, p.wifi_band, p.wifi_channel, p.bandwidth_mhz, p.sample_period_us,
        p.gap_us, p.trim_samples, p.hampel_half_window, p.sos_sections, p.layer_count, p.gru_hidden,
        p.gru_input, p.window_steps, p.hop_steps, p.total_stride, p.votes_needed, p.votes_window,
        p.refractory_ms, p.energy_window, p.severity_window, p.severity_min, p.has_float, p.metadata_len,
    };
    float reals[HARNESS_FLOATS] = {
        p.hampel_sigmas, p.hampel_min_scale, p.input_scale, p.w_out_scale, p.out_bias,
        p.threshold_probability, p.threshold_logit, p.gate_threshold, p.stillness_threshold,
        p.layers[0].output_scale, p.out_bias_f32, (float)(p.sha256 - p.data),
    };
    memcpy(ints, values, sizeof(values));
    memcpy(floats, reals, sizeof(reals));
    memcpy(model_id, p.model_id, sizeof(p.model_id));
    return WSM_OK;
}

int64_t harness_arena_size(const uint8_t *data, uint32_t size, int32_t mode)
{
    wsm_package_t p;                       // Parsed package.
    wsm_status_t status = wsm_parse(data, size, &p);
    return status == WSM_OK ? (int64_t)fall_detector_arena_size(&p, (fall_mode_t)mode) : -(int64_t)status;
}

void harness_tanh_table(int16_t *out) { memcpy(out, fixed_tanh_table, sizeof(fixed_tanh_table)); }
int32_t harness_tanh(int32_t x) { return fixed_tanh_q12(x); }
int32_t harness_sigmoid(int32_t x) { return fixed_sigmoid_q12(x); }
int32_t harness_requant(int32_t acc, int32_t multiplier, uint8_t shift) { return fixed_requant(acc, multiplier, shift); }

// ------------------------------------------------------------------------------------------
// Signal path only
// ------------------------------------------------------------------------------------------

typedef struct {
    float *out;                            // [capacity][C] processed samples.
    uint64_t *t;                           // [capacity] sample times.
    uint32_t *segment;                     // [capacity] segment index of each sample.
    uint32_t capacity;                     // Rows available.
    uint32_t channels;                     // C.
    uint32_t count;                        // Samples emitted (may exceed capacity).
    uint32_t segment_index;                // Breaks seen so far.
} dsp_sink_t;

static void dsp_sample(void *context, const float *x, uint64_t t_us)
{
    dsp_sink_t *sink = context;
    if (sink->count < sink->capacity) {
        memcpy(sink->out + (size_t)sink->count * sink->channels, x, sink->channels * sizeof(float));
        sink->t[sink->count] = t_us;
        sink->segment[sink->count] = sink->segment_index;
    }
    ++sink->count;
}

static void dsp_break(void *context) { ++((dsp_sink_t *)context)->segment_index; }

// Frames are rows of `frame_bytes` bytes; `lengths` gives each frame's CSI length.
int64_t harness_dsp_run(const uint8_t *data, uint32_t size, const uint64_t *t, const int8_t *csi,
                        const uint16_t *lengths, uint32_t frames, uint32_t frame_bytes,
                        float *out, uint64_t *out_t, uint32_t *out_segment, uint32_t capacity, uint32_t *stats)
{
    wsm_package_t p;                       // Parsed package.
    wsm_status_t status = wsm_parse(data, size, &p);
    if (status != WSM_OK)
        return -(int64_t)status;
    static csi_dsp_t dsp;                  // Large state: keep it off the stack.
    inference_arena_t arena = { (uint8_t *)g_arena, sizeof(g_arena), 0 };
    csi_dsp_layout(&dsp, &p, &arena);
    if (inference_arena_failed(&arena))
        return -(int64_t)WSM_ERR_ARENA;
    dsp_sink_t sink = { out, out_t, out_segment, capacity, p.channels, 0, 0 };
    csi_dsp_init(&dsp, &p, dsp_sample, dsp_break, &sink);
    for (uint32_t i = 0; i < frames; ++i)
        csi_dsp_push(&dsp, t[i], csi + (size_t)i * frame_bytes, lengths[i]);
    stats[0] = dsp.stats.frames;
    stats[1] = dsp.stats.rejected_length;
    stats[2] = dsp.stats.duplicates;
    stats[3] = dsp.stats.breaks;
    stats[4] = dsp.stats.samples;
    return sink.count;
}

// ------------------------------------------------------------------------------------------
// Network only (one segment of processed samples)
// ------------------------------------------------------------------------------------------

static int64_t network_run(const uint8_t *data, uint32_t size, fall_mode_t mode, const float *x,
                           const int16_t *q, uint32_t samples, float *logits, uint32_t capacity)
{
    wsm_package_t p;                       // Parsed package.
    wsm_status_t status = wsm_parse(data, size, &p);
    if (status != WSM_OK)
        return -(int64_t)status;
    if (mode == FALL_MODE_FLOAT && !p.has_float)
        return -(int64_t)WSM_ERR_UNSUPPORTED;
    static fall_model_t model;             // Large state: keep it off the stack.
    inference_arena_t arena = { (uint8_t *)g_arena, sizeof(g_arena), 0 };
    fall_model_layout(&model, &p, mode, &arena);
    if (inference_arena_failed(&arena))
        return -(int64_t)WSM_ERR_ARENA;
    fall_model_init(&model, &p, mode);
    uint32_t count = 0;                    // Windows evaluated.
    for (uint32_t i = 0; i < samples; ++i) {
        bool ready = q ? fall_model_push_quantized(&model, q + (size_t)i * p.channels)
                       : fall_model_push(&model, x + (size_t)i * p.channels);
        if (ready) {
            float logit = fall_model_window_logit(&model);
            if (count < capacity)
                logits[count] = logit;
            ++count;
        }
    }
    return count;
}

int64_t harness_network_run(const uint8_t *data, uint32_t size, int32_t mode, const float *x, uint32_t samples,
                            float *logits, uint32_t capacity)
{
    return network_run(data, size, (fall_mode_t)mode, x, NULL, samples, logits, capacity);
}

int64_t harness_network_run_quantized(const uint8_t *data, uint32_t size, const int16_t *q, uint32_t samples,
                                      float *logits, uint32_t capacity)
{
    return network_run(data, size, FALL_MODE_INT, NULL, q, samples, logits, capacity);
}

// ------------------------------------------------------------------------------------------
// Event outputs shared by the alarm and detector entry points
// ------------------------------------------------------------------------------------------

typedef struct {
    uint64_t *window_t;                    // [window_capacity]
    float *window_logit;                   // [window_capacity]
    uint8_t *window_gated;                 // [window_capacity]
    uint32_t window_capacity;
    uint64_t *alarm_t;                     // [alarm_capacity]
    float *alarm_p;                        // [alarm_capacity]
    uint32_t alarm_capacity;
    uint64_t *severity_t;                  // [severity_capacity] alarm time of each verdict.
    int32_t *severity_value;               // [severity_capacity] fall_severity_t.
    uint32_t *severity_samples;            // [severity_capacity] energy values counted.
    uint32_t severity_capacity;
    uint32_t counts[3];                    // Windows, alarms, severities (may exceed capacity).
} event_sink_t;

static void on_window(void *context, uint64_t t_us, float logit, bool gated)
{
    event_sink_t *sink = context;
    uint32_t i = sink->counts[0]++;        // Slot of this window.
    if (i < sink->window_capacity) {
        sink->window_t[i] = t_us;
        sink->window_logit[i] = logit;
        sink->window_gated[i] = gated;
    }
}

static void on_alarm(void *context, uint64_t t_us, float probability)
{
    event_sink_t *sink = context;
    uint32_t i = sink->counts[1]++;        // Slot of this alarm.
    if (i < sink->alarm_capacity) {
        sink->alarm_t[i] = t_us;
        sink->alarm_p[i] = probability;
    }
}

static void on_severity(void *context, uint64_t alarm_t_us, fall_severity_t severity, uint32_t samples)
{
    event_sink_t *sink = context;
    uint32_t i = sink->counts[2]++;        // Slot of this verdict.
    if (i < sink->severity_capacity) {
        sink->severity_t[i] = alarm_t_us;
        sink->severity_value[i] = (int32_t)severity;
        sink->severity_samples[i] = samples;
    }
}

static event_sink_t make_sink(uint64_t *window_t, float *window_logit, uint8_t *window_gated, uint32_t window_capacity,
                              uint64_t *alarm_t, float *alarm_p, uint32_t alarm_capacity, uint64_t *severity_t,
                              int32_t *severity_value, uint32_t *severity_samples, uint32_t severity_capacity)
{
    event_sink_t sink = { window_t, window_logit, window_gated, window_capacity, alarm_t, alarm_p, alarm_capacity,
                          severity_t, severity_value, severity_samples, severity_capacity, { 0, 0, 0 } };
    return sink;
}

// ------------------------------------------------------------------------------------------
// Post-processing only: processed samples plus the logit of the windows ending at them
// ------------------------------------------------------------------------------------------

int64_t harness_alarm_run(const uint8_t *data, uint32_t size, const float *x, const uint64_t *t,
                          const int32_t *segment, const uint8_t *window_due, const float *window_logit_in,
                          uint32_t samples, uint64_t *window_t, float *window_logit, uint8_t *window_gated,
                          uint32_t window_capacity, uint64_t *alarm_t, float *alarm_p, uint32_t alarm_capacity,
                          uint64_t *severity_t, int32_t *severity_value, uint32_t *severity_samples,
                          uint32_t severity_capacity, uint32_t *counts)
{
    wsm_package_t p;                       // Parsed package.
    wsm_status_t status = wsm_parse(data, size, &p);
    if (status != WSM_OK)
        return -(int64_t)status;
    static fall_alarm_t alarm;             // Large state: keep it off the stack.
    inference_arena_t arena = { (uint8_t *)g_arena, sizeof(g_arena), 0 };
    fall_alarm_layout(&alarm, &p, &arena);
    if (inference_arena_failed(&arena))
        return -(int64_t)WSM_ERR_ARENA;
    fall_alarm_init(&alarm, &p);
    event_sink_t sink = make_sink(window_t, window_logit, window_gated, window_capacity, alarm_t, alarm_p,
                                  alarm_capacity, severity_t, severity_value, severity_samples, severity_capacity);
    fall_callbacks_t callbacks = { on_window, on_alarm, on_severity, &sink };
    for (uint32_t i = 0; i < samples; ++i) {
        if (i > 0 && segment[i] != segment[i - 1])
            fall_alarm_break(&alarm, &callbacks);
        fall_alarm_sample(&alarm, x + (size_t)i * p.channels, &callbacks);
        if (window_due[i]) {
            bool gated = !fall_alarm_gate_open(&alarm);
            float logit = gated ? -INFINITY : window_logit_in[i];
            on_window(&sink, t[i], logit, gated);
            fall_alarm_window(&alarm, t[i], logit, gated, &callbacks);
        }
    }
    fall_alarm_break(&alarm, &callbacks);  // The recording ends: finish pending severities.
    memcpy(counts, sink.counts, sizeof(sink.counts));
    return 0;
}

// ------------------------------------------------------------------------------------------
// Complete detector: raw frames in, events out
// ------------------------------------------------------------------------------------------

int64_t harness_detector_run(const uint8_t *data, uint32_t size, int32_t mode, const uint64_t *t, const int8_t *csi,
                             const uint16_t *lengths, uint32_t frames, uint32_t frame_bytes, uint64_t final_tick_us,
                             uint64_t *window_t, float *window_logit, uint8_t *window_gated, uint32_t window_capacity,
                             uint64_t *alarm_t, float *alarm_p, uint32_t alarm_capacity, uint64_t *severity_t,
                             int32_t *severity_value, uint32_t *severity_samples, uint32_t severity_capacity,
                             uint32_t *counts)
{
    wsm_package_t p;                       // Parsed package.
    wsm_status_t status = wsm_parse(data, size, &p);
    if (status != WSM_OK)
        return -(int64_t)status;
    static fall_detector_t detector;       // Large state: keep it off the stack.
    event_sink_t sink = make_sink(window_t, window_logit, window_gated, window_capacity, alarm_t, alarm_p,
                                  alarm_capacity, severity_t, severity_value, severity_samples, severity_capacity);
    fall_callbacks_t callbacks = { on_window, on_alarm, on_severity, &sink };
    status = fall_detector_init(&detector, &p, (fall_mode_t)mode, g_arena, sizeof(g_arena), &callbacks);
    if (status != WSM_OK)
        return -(int64_t)status;
    for (uint32_t i = 0; i < frames; ++i)
        fall_detector_push(&detector, t[i], csi + (size_t)i * frame_bytes, lengths[i]);
    if (final_tick_us)
        fall_detector_tick(&detector, final_tick_us);
    memcpy(counts, sink.counts, sizeof(sink.counts));
    return (int64_t)fall_detector_arena_size(&p, (fall_mode_t)mode);
}
