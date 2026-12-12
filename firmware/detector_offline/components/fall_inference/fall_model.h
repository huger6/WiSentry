#pragma once

// Streaming CnnGru (docs/model_package.md). The front end runs once per processed sample,
// like the unpadded causal convolutions of ml_pipeline/training/models.py, and keeps the
// last `window_steps` outputs in a ring. When a window is due, the GRU head runs over that
// ring from a zero state and returns one logit.
//
// FALL_MODE_INT is the device engine (int8 weights, int16 activations, integer GRU).
// FALL_MODE_FLOAT runs the float reference weights of the NETWORK_F32 section; it exists
// for host parity tests and for measuring the cost of float inference on the device.

#include <stdbool.h>
#include <stdint.h>
#include "inference_arena.h"
#include "model_package.h"

typedef enum {
    FALL_MODE_INT = 0,
    FALL_MODE_FLOAT = 1,
} fall_mode_t;

typedef struct {
    uint16_t in;                           // Input channels.
    uint16_t out;                          // Output channels.
    uint8_t kernel;                        // Taps over time.
    uint8_t stride;                        // Inputs per output.
    uint8_t activation;                    // WSM_ACTIVATION_*.
    uint8_t pos;                           // Next history row (0..kernel-1).
    uint32_t count;                        // Inputs received in this segment.
    const int8_t *weight;                  // int8 [out][kernel][in] (integer mode).
    int32_t *bias;                         // [out] accumulator units (integer mode).
    int32_t *multiplier;                   // [out] requantization mantissas (integer mode).
    uint8_t *shift;                        // [out] requantization shifts (integer mode).
    const uint8_t *weight_f32;             // f32 [out][kernel][in] (float mode).
    const uint8_t *bias_f32;               // f32 [out] (float mode).
    void *history;                         // [2 * kernel][in]: every input stored twice so the
                                           // last `kernel` inputs are always contiguous.
    void *output;                          // [out] scratch.
} fall_layer_t;

typedef struct {
    fall_mode_t mode;                      // Engine.
    uint8_t layer_count;                   // Front-end layers.
    uint16_t channels;                     // Network input channels (C).
    uint16_t input_dim;                    // GRU input size (I).
    uint16_t hidden;                       // GRU hidden size (H).
    uint16_t steps;                        // Front-end steps per window (T).
    uint16_t hop;                          // Front-end steps between windows.
    float input_scale;                     // Network input quantization step.
    fall_layer_t layers[WSM_MAX_LAYERS];   // Front-end layers.
    void *input;                           // [C] quantized input (integer mode).
    void *features;                        // [T][I] ring of front-end outputs.
    uint16_t feature_pos;                  // Next ring row; the oldest row once full.
    uint32_t feature_count;                // Front-end outputs in this segment.

    const int8_t *w_ih;                    // int8 [3H][I].
    const int8_t *w_hh;                    // int8 [3H][H].
    const int8_t *w_out;                   // int8 [H].
    int32_t *b_ih;                         // [3H] (integer mode).
    int32_t *m_ih;                         // [3H] (integer mode).
    uint8_t *s_ih;                         // [3H] (integer mode).
    int32_t *b_hh;                         // [3H] (integer mode).
    int32_t *m_hh;                         // [3H] (integer mode).
    uint8_t *s_hh;                         // [3H] (integer mode).
    float out_step;                        // w_out_scale / 32768.
    float out_bias;                        // Output bias.
    const uint8_t *w_ih_f32;               // f32 [3H][I] (float mode).
    const uint8_t *b_ih_f32;               // f32 [3H] (float mode).
    const uint8_t *w_hh_f32;               // f32 [3H][H] (float mode).
    const uint8_t *b_hh_f32;               // f32 [3H] (float mode).
    const uint8_t *w_out_f32;              // f32 [H] (float mode).
    float out_bias_f32;                    // Float output bias.
    void *gi;                              // [3H] input-to-hidden pre-activations.
    void *gh;                              // [3H] hidden-to-hidden pre-activations.
    void *h;                               // [H] hidden state.
} fall_model_t;

// Allocate buffers from `arena` (sizing pass when arena->base is NULL).
void fall_model_layout(fall_model_t *model, const wsm_package_t *package, fall_mode_t mode,
                       inference_arena_t *arena);

// Copy parameters and reset. Call after a real layout; FALL_MODE_FLOAT needs has_float.
void fall_model_init(fall_model_t *model, const wsm_package_t *package, fall_mode_t mode);

// Forget the current segment (front-end histories and the feature ring).
void fall_model_reset(fall_model_t *model);

// Push one processed sample (C floats). Returns true when a window is due; then call
// fall_model_window_logit, or skip it when the motion gate is closed.
bool fall_model_push(fall_model_t *model, const float *x);

// Integer mode only: push an already quantized input (C int16 values).
bool fall_model_push_quantized(fall_model_t *model, const int16_t *q);

// Run the GRU head over the last T front-end outputs and return the window's logit.
float fall_model_window_logit(fall_model_t *model);
