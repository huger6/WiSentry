#include "fall_alarm.h"

#include <math.h>
#include <string.h>

static void energy_layout(fall_energy_t *energy, uint16_t channels, inference_arena_t *arena)
{
    energy->sum = inference_arena_alloc(arena, channels * sizeof(float));
    energy->sum2 = inference_arena_alloc(arena, channels * sizeof(float));
}

static void energy_reset(fall_energy_t *energy, uint16_t channels)
{
    memset(energy->sum, 0, channels * sizeof(float));
    memset(energy->sum2, 0, channels * sizeof(float));
    energy->seen = 0;
}

// Mean over subcarriers of the population variance over the last min(seen, W) samples,
// as ml_pipeline/shared/signal.py:trailing_variance.
static float energy_value(const fall_alarm_t *alarm, const fall_energy_t *energy)
{
    float n = (float)(energy->seen < alarm->window ? energy->seen : alarm->window); // Samples in the window.
    float total = 0.0f;                    // Sum of the per-subcarrier variances.
    for (uint16_t c = 0; c < alarm->channels; ++c) {
        float mean = energy->sum[c] / n;   // Window mean.
        float variance = energy->sum2[c] / n - mean * mean;
        if (variance > 0.0f)
            total += variance;
    }
    return total / (float)alarm->channels;
}

// Add the newest sample (already stored in the history) and drop the one leaving the window.
// Every W samples the sums are recomputed from the history, so rounding never accumulates.
static float energy_update(fall_alarm_t *alarm, fall_energy_t *energy, const float *x)
{
    uint16_t channels = alarm->channels;   // C.
    bool full = energy->seen >= alarm->window; // The window already holds W samples.
    for (uint16_t c = 0; c < channels; ++c) {
        energy->sum[c] += x[c];
        energy->sum2[c] += x[c] * x[c];
        if (full) {
            energy->sum[c] -= alarm->leaving[c];
            energy->sum2[c] -= alarm->leaving[c] * alarm->leaving[c];
        }
    }
    ++energy->seen;
    if (energy->seen % alarm->window == 0) {
        for (uint16_t c = 0; c < channels; ++c) {
            float sum = 0.0f;              // Exact window sum.
            float sum2 = 0.0f;             // Exact window sum of squares.
            for (uint16_t r = 0; r < alarm->window; ++r) {
                float v = alarm->history[(size_t)r * channels + c]; // One stored sample.
                sum += v;
                sum2 += v * v;
            }
            energy->sum[c] = sum;
            energy->sum2[c] = sum2;
        }
    }
    return energy_value(alarm, energy);
}

void fall_alarm_layout(fall_alarm_t *alarm, const wsm_package_t *package, inference_arena_t *arena)
{
    uint16_t channels = package->channels; // C.
    alarm->history = inference_arena_alloc(arena, (size_t)package->energy_window * channels * sizeof(float));
    alarm->leaving = inference_arena_alloc(arena, channels * sizeof(float));
    energy_layout(&alarm->gate, channels, arena);
    uint32_t core = (uint32_t)package->window_steps * package->total_stride; // Window core samples.
    alarm->gate_energy = isnan(package->gate_threshold) ? NULL : inference_arena_alloc(arena, core * sizeof(float));
    for (int i = 0; i < FALL_MAX_SEVERITY_TRACKERS; ++i)
        energy_layout(&alarm->trackers[i].energy, channels, arena);
}

static void reset_segment(fall_alarm_t *alarm)
{
    alarm->history_pos = 0;
    alarm->history_count = 0;
    energy_reset(&alarm->gate, alarm->channels);
    alarm->gate_pos = 0;
    if (alarm->gate_enabled)
        memset(alarm->gate_energy, 0, alarm->core * sizeof(float));
    alarm->vote_bits = 0;
    for (int i = 0; i < WSM_MAX_VOTES; ++i)
        alarm->recent_logits[i] = -INFINITY;
    alarm->recent_pos = 0;
}

void fall_alarm_init(fall_alarm_t *alarm, const wsm_package_t *package)
{
    alarm->channels = package->channels;
    alarm->window = package->energy_window;
    alarm->gate_enabled = !isnan(package->gate_threshold);
    alarm->gate_threshold = package->gate_threshold;
    alarm->core = (uint32_t)package->window_steps * package->total_stride;
    alarm->threshold_logit = package->threshold_logit;
    alarm->votes_needed = package->votes_needed;
    alarm->votes_window = package->votes_window;
    alarm->refractory_us = (uint64_t)package->refractory_ms * 1000u;
    alarm->has_alarm = false;
    alarm->last_alarm_t_us = 0;
    alarm->stillness = package->stillness_threshold;
    alarm->severity_window = package->severity_window;
    alarm->severity_min = package->severity_min;
    for (int i = 0; i < FALL_MAX_SEVERITY_TRACKERS; ++i)
        alarm->trackers[i].active = false;
    reset_segment(alarm);
}

static fall_severity_t verdict(const fall_severity_tracker_t *tracker)
{
    // More than half of the values at or below the threshold <=> median at or below it.
    return 2u * tracker->below > tracker->count ? FALL_SEVERITY_NO_RECOVERY : FALL_SEVERITY_RECOVERED;
}

static void finish(fall_severity_tracker_t *tracker, fall_severity_t severity, const fall_callbacks_t *callbacks)
{
    tracker->active = false;
    if (callbacks && callbacks->on_severity)
        callbacks->on_severity(callbacks->context, tracker->alarm_t_us, severity, tracker->count);
}

void fall_alarm_break(fall_alarm_t *alarm, const fall_callbacks_t *callbacks)
{
    for (int i = 0; i < FALL_MAX_SEVERITY_TRACKERS; ++i) {
        fall_severity_tracker_t *tracker = &alarm->trackers[i];
        if (tracker->active)
            finish(tracker, tracker->count >= alarm->severity_min ? verdict(tracker) : FALL_SEVERITY_UNKNOWN,
                   callbacks);
    }
    reset_segment(alarm);
}

void fall_alarm_sample(fall_alarm_t *alarm, const float *x, const fall_callbacks_t *callbacks)
{
    size_t row = alarm->channels * sizeof(float); // Bytes per sample.
    if (alarm->history_count >= alarm->window)
        memcpy(alarm->leaving, &alarm->history[(size_t)alarm->history_pos * alarm->channels], row);
    memcpy(&alarm->history[(size_t)alarm->history_pos * alarm->channels], x, row);
    alarm->history_pos = (uint16_t)((alarm->history_pos + 1u) % alarm->window);
    ++alarm->history_count;

    if (alarm->gate_enabled) {
        alarm->gate_energy[alarm->gate_pos] = energy_update(alarm, &alarm->gate, x);
        alarm->gate_pos = (alarm->gate_pos + 1u) % alarm->core;
    }
    for (int i = 0; i < FALL_MAX_SEVERITY_TRACKERS; ++i) {
        fall_severity_tracker_t *tracker = &alarm->trackers[i];
        if (!tracker->active)
            continue;
        float energy = energy_update(alarm, &tracker->energy, x); // Motion energy since the alarm.
        ++tracker->count;
        tracker->below += energy <= alarm->stillness;
        if (tracker->count >= alarm->severity_window)
            finish(tracker, verdict(tracker), callbacks);
    }
}

bool fall_alarm_gate_open(const fall_alarm_t *alarm)
{
    if (!alarm->gate_enabled)
        return true;
    float peak = 0.0f;                     // Largest energy in the window core.
    for (uint32_t i = 0; i < alarm->core; ++i)
        if (alarm->gate_energy[i] > peak)
            peak = alarm->gate_energy[i];
    return peak >= alarm->gate_threshold;
}

// Start assessing the alarm raised at the latest sample (the newest history row).
static void start_severity(fall_alarm_t *alarm, uint64_t t_us, const fall_callbacks_t *callbacks)
{
    if (isnan(alarm->stillness)) {
        if (callbacks && callbacks->on_severity)
            callbacks->on_severity(callbacks->context, t_us, FALL_SEVERITY_UNKNOWN, 0);
        return;
    }
    for (int i = 0; i < FALL_MAX_SEVERITY_TRACKERS; ++i) {
        fall_severity_tracker_t *tracker = &alarm->trackers[i];
        if (tracker->active)
            continue;
        uint16_t newest = (uint16_t)((alarm->history_pos + alarm->window - 1u) % alarm->window); // Alarm sample.
        const float *x = &alarm->history[(size_t)newest * alarm->channels];
        energy_reset(&tracker->energy, alarm->channels);
        for (uint16_t c = 0; c < alarm->channels; ++c) {
            tracker->energy.sum[c] = x[c];
            tracker->energy.sum2[c] = x[c] * x[c];
        }
        tracker->energy.seen = 1;
        tracker->active = true;
        tracker->alarm_t_us = t_us;
        tracker->count = 1;                // The alarm sample itself: variance 0.
        tracker->below = energy_value(alarm, &tracker->energy) <= alarm->stillness;
        if (tracker->count >= alarm->severity_window)
            finish(tracker, verdict(tracker), callbacks);
        return;
    }
    if (callbacks && callbacks->on_severity) // Every tracker busy: cannot assess this alarm.
        callbacks->on_severity(callbacks->context, t_us, FALL_SEVERITY_UNKNOWN, 0);
}

bool fall_alarm_window(fall_alarm_t *alarm, uint64_t t_us, float logit, bool gated,
                       const fall_callbacks_t *callbacks)
{
    bool vote = !gated && logit >= alarm->threshold_logit; // This window's decision.
    uint8_t mask = (uint8_t)((1u << alarm->votes_window) - 1u); // Recent windows that count.
    alarm->vote_bits = (uint8_t)(((alarm->vote_bits << 1) | (vote ? 1u : 0u)) & mask);
    alarm->recent_logits[alarm->recent_pos] = gated ? -INFINITY : logit;
    alarm->recent_pos = (uint8_t)((alarm->recent_pos + 1u) % alarm->votes_window);

    uint8_t votes = 0;                     // Windows above the threshold among the recent ones.
    for (uint8_t bits = alarm->vote_bits; bits; bits &= (uint8_t)(bits - 1u))
        ++votes;
    if (votes < alarm->votes_needed)
        return false;
    // As evaluate.capture_alarms: an earlier time (clock reset) never ends the refractory period.
    if (alarm->has_alarm && t_us < alarm->last_alarm_t_us + alarm->refractory_us)
        return false;
    alarm->has_alarm = true;
    alarm->last_alarm_t_us = t_us;

    float best = -INFINITY;                // Highest recent logit.
    for (uint8_t i = 0; i < alarm->votes_window; ++i)
        if (alarm->recent_logits[i] > best)
            best = alarm->recent_logits[i];
    if (callbacks && callbacks->on_alarm)
        callbacks->on_alarm(callbacks->context, t_us, 1.0f / (1.0f + expf(-best)));
    start_severity(alarm, t_us, callbacks);
    return true;
}
