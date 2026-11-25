#pragma once

// Complete on-device fall detector: raw CSI frames in, window logits, alarms and severities
// out through callbacks. It chains csi_dsp, fall_model and fall_alarm, and keeps all of its
// state in one caller-provided arena, so it never allocates. Pure C: the host tests drive it
// with recorded captures and compare it with the Python training pipeline.

#include <stddef.h>
#include <stdint.h>
#include "csi_dsp.h"
#include "fall_alarm.h"
#include "fall_model.h"
#include "model_package.h"

typedef struct {
    uint32_t windows;                      // Windows evaluated (GRU run).
    uint32_t gated;                        // Windows skipped by the motion gate.
    uint32_t alarms;                       // Alarms raised.
} fall_detector_stats_t;

typedef struct {
    wsm_package_t package;                 // Parsed package (points into the caller's buffer).
    fall_mode_t mode;                      // Integer or float engine.
    csi_dsp_t dsp;                         // Signal path.
    fall_model_t model;                    // Network.
    fall_alarm_t alarm;                    // Post-processing.
    fall_callbacks_t callbacks;            // Outputs.
    fall_detector_stats_t stats;           // Counters.
} fall_detector_t;

// Arena bytes `fall_detector_init` needs for this package and engine.
size_t fall_detector_arena_size(const wsm_package_t *package, fall_mode_t mode);

// Prepare a detector. Returns WSM_ERR_UNSUPPORTED for FALL_MODE_FLOAT without float weights
// and WSM_ERR_ARENA when the arena is too small.
wsm_status_t fall_detector_init(fall_detector_t *detector, const wsm_package_t *package, fall_mode_t mode,
                                void *arena, size_t arena_size, const fall_callbacks_t *callbacks);

// Feed one raw CSI frame with its device timestamp.
void fall_detector_push(fall_detector_t *detector, uint64_t t_us, const int8_t *csi, uint16_t len);

// Call periodically: ends the segment, and finishes pending severities, when frames stop.
void fall_detector_tick(fall_detector_t *detector, uint64_t now_us);

// Forget the current segment, as if the stream had a gap.
void fall_detector_reset(fall_detector_t *detector);
