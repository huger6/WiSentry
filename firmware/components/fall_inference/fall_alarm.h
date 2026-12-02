#pragma once

// Post-processing of window logits (ml_pipeline/training/evaluate.py): motion energy,
// the optional motion gate, votes with a refractory period, and the stillness check that
// assigns a severity after each alarm.

#include <stdbool.h>
#include <stdint.h>
#include "inference_arena.h"
#include "model_package.h"

#define FALL_MAX_SEVERITY_TRACKERS 4

typedef enum {
    FALL_SEVERITY_UNKNOWN = 0,             // Not enough data after the alarm, or no threshold.
    FALL_SEVERITY_RECOVERED = 1,           // Moving again after the fall.
    FALL_SEVERITY_NO_RECOVERY = 2,         // Still after the fall.
} fall_severity_t;

typedef struct {
    void (*on_window)(void *context, uint64_t t_us, float logit, bool gated);
    void (*on_alarm)(void *context, uint64_t t_us, float probability);
    void (*on_severity)(void *context, uint64_t alarm_t_us, fall_severity_t severity, uint32_t samples);
    void *context;                         // Passed to every callback.
} fall_callbacks_t;

// Trailing variance accumulator: running sums over the last `window` samples.
typedef struct {
    float *sum;                            // [C] sum of x.
    float *sum2;                           // [C] sum of x^2.
    uint32_t seen;                         // Samples added since the last reset.
} fall_energy_t;

typedef struct {
    bool active;                           // Assessing an alarm.
    uint64_t alarm_t_us;                   // Time of the alarm being assessed.
    uint32_t count;                        // Energy values counted (N).
    uint32_t below;                        // Values at or below the stillness threshold.
    fall_energy_t energy;                  // Trailing variance restarted at the alarm.
} fall_severity_tracker_t;

typedef struct {
    uint16_t channels;                     // C.
    uint16_t window;                       // Energy window W (samples).
    float *history;                        // [W][C] last W samples of the segment.
    float *leaving;                        // [C] sample leaving the window.
    uint16_t history_pos;                  // Next history row.
    uint32_t history_count;                // Samples in this segment.

    bool gate_enabled;                     // gate_threshold is a number.
    float gate_threshold;                  // Minimum peak energy to run the GRU.
    fall_energy_t gate;                    // Trailing variance since the segment start.
    float *gate_energy;                    // [core] recent gate energies.
    uint32_t core;                         // Window core: steps * total stride (samples).
    uint32_t gate_pos;                     // Next gate_energy slot.

    float threshold_logit;                 // A window votes at or above this logit.
    uint8_t votes_needed;                  // Votes for an alarm...
    uint8_t votes_window;                  // ...among this many recent windows.
    uint8_t vote_bits;                     // Recent decisions, newest in bit 0.
    float recent_logits[WSM_MAX_VOTES];    // Logits of the recent windows (-inf when gated).
    uint8_t recent_pos;                    // Next recent_logits slot.
    uint64_t refractory_us;                // Minimum time between alarms.
    bool has_alarm;                        // An alarm has fired (refractory reference set).
    uint64_t last_alarm_t_us;              // Time of the last alarm.

    float stillness;                       // NaN = severity always unknown.
    uint16_t severity_window;              // Samples assessed after an alarm.
    uint16_t severity_min;                 // Fewer samples give an unknown severity.
    fall_severity_tracker_t trackers[FALL_MAX_SEVERITY_TRACKERS]; // Concurrent assessments.
} fall_alarm_t;

void fall_alarm_layout(fall_alarm_t *alarm, const wsm_package_t *package, inference_arena_t *arena);
void fall_alarm_init(fall_alarm_t *alarm, const wsm_package_t *package);

// The segment ended: finish open severity assessments and reset votes and energies.
// The refractory period carries across segments.
void fall_alarm_break(fall_alarm_t *alarm, const fall_callbacks_t *callbacks);

// Account for one processed sample. Call before fall_alarm_window for the same sample.
void fall_alarm_sample(fall_alarm_t *alarm, const float *x, const fall_callbacks_t *callbacks);

// True when the GRU should run for the window ending at the latest sample.
bool fall_alarm_gate_open(const fall_alarm_t *alarm);

// Account for the window ending at the latest sample. Returns true when it raises an alarm.
bool fall_alarm_window(fall_alarm_t *alarm, uint64_t t_us, float logit, bool gated,
                       const fall_callbacks_t *callbacks);
