#pragma once

// Streaming version of the training signal path (ml_pipeline/training/dataset.py):
// amplitudes -> segments -> uniform grid -> Hampel -> causal band-pass -> trim.
// One raw CSI frame can produce zero, one or several processed samples; each is passed
// to `on_sample`. `on_break` runs when a segment ends (gap, clock reset, or no frames
// for longer than gap_us), before any sample of the next segment.

#include <stdbool.h>
#include <stdint.h>
#include "inference_arena.h"
#include "model_package.h"

typedef void (*csi_dsp_sample_fn)(void *context, const float *x, uint64_t t_us);
typedef void (*csi_dsp_break_fn)(void *context);

typedef struct {
    uint32_t frames;                       // Frames pushed.
    uint32_t rejected_length;              // Frames whose length differs from csi_len.
    uint32_t duplicates;                   // Frames with the previous frame's timestamp.
    uint32_t breaks;                       // Segments ended.
    uint32_t samples;                      // Processed samples emitted.
} csi_dsp_stats_t;

typedef struct {
    // Configuration copied from the package.
    uint16_t channels;                     // Subcarriers used (C).
    uint16_t csi_len;                      // Expected raw CSI bytes.
    uint16_t trim;                         // Band-pass outputs dropped per segment.
    uint8_t half;                          // Hampel half window h.
    uint8_t sections;                      // Band-pass sections S.
    uint32_t period_us;                    // Grid period.
    uint32_t gap_us;                       // Segment break threshold.
    float sigmas;                          // Hampel threshold in MAD units.
    float min_scale;                       // Lower bound of the scaled MAD.
    uint16_t *subcarriers;                 // [C] amplitude indices.
    float *sos;                            // [S][6] b0 b1 b2 a0 a1 a2.
    float *zi;                             // [S][2] unit-step initial state.

    // Segment state.
    bool in_segment;                       // A segment is open.
    uint64_t last_t;                       // Timestamp of the last accepted frame.
    uint64_t next_grid_t;                  // Next grid time to emit.
    uint32_t pushed;                       // Grid rows pushed into the Hampel ring, padding included.
    uint32_t filtered;                     // Band-pass outputs in this segment.
    uint8_t ring_pos;                      // Next Hampel ring row.
    float *prev;                           // [C] amplitudes of the last accepted frame.
    float *cur;                            // [C] amplitudes of the current frame.
    float *grid;                           // [C] interpolated grid sample.
    float *ring;                           // [2h+1][C] Hampel window.
    float *window;                         // [2h+1] sort scratch.
    float *hampel_out;                     // [C] Hampel output.
    float *out;                            // [C] band-pass output.
    float *state;                          // [C][S][2] band-pass state.

    csi_dsp_sample_fn on_sample;           // Receives every processed sample.
    csi_dsp_break_fn on_break;             // Called when a segment ends.
    void *context;                         // Passed to both callbacks.
    csi_dsp_stats_t stats;                 // Counters.
} csi_dsp_t;

// Allocate buffers from `arena` (sizing pass when arena->base is NULL).
void csi_dsp_layout(csi_dsp_t *dsp, const wsm_package_t *package, inference_arena_t *arena);

// Copy the configuration and start with no open segment. Call after a real layout.
void csi_dsp_init(csi_dsp_t *dsp, const wsm_package_t *package, csi_dsp_sample_fn on_sample,
                  csi_dsp_break_fn on_break, void *context);

// Feed one raw CSI frame (signed I/Q bytes as received from the Wi-Fi driver).
void csi_dsp_push(csi_dsp_t *dsp, uint64_t t_us, const int8_t *csi, uint16_t len);

// End the open segment when no frame arrived for longer than gap_us.
void csi_dsp_tick(csi_dsp_t *dsp, uint64_t now_us);

// End the open segment now (no effect without one).
void csi_dsp_break(csi_dsp_t *dsp);
