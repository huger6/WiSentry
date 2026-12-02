#pragma once

// Parser and validator for model packages (docs/model_package.md). Pure C with no
// ESP-IDF dependency, so the host tests compile it unchanged. The parser never copies
// tensors: the returned description points into the caller's buffer, which must stay
// valid (and 4-byte aligned) while the package is in use. It does not verify the
// SHA-256 trailer; the model store does that before calling it.

#include <stdbool.h>
#include <stdint.h>
#include "wsm_format.h"

typedef enum {
    WSM_OK = 0,
    WSM_ERR_ARGUMENT = 1,      // NULL pointer, or a buffer that is not 4-byte aligned.
    WSM_ERR_SIZE = 2,          // Too small, too large, or different from total_size.
    WSM_ERR_MAGIC = 3,
    WSM_ERR_VERSION = 4,       // Unknown format_version or header_size.
    WSM_ERR_SECTION = 5,       // Section outside the file, duplicated, or missing.
    WSM_ERR_LENGTH = 6,        // Payload length differs from what its dimensions imply.
    WSM_ERR_LIMIT = 7,         // A value outside the documented limits.
    WSM_ERR_UNSUPPORTED = 8,   // Unknown architecture or gate format.
    WSM_ERR_ARENA = 9,         // The detector arena is too small (reported by the detector).
} wsm_status_t;

// One front-end layer. Integer tensors are always present; float tensors only when the
// package has a NETWORK_F32 section. Multi-byte arrays are little-endian raw bytes.
typedef struct {
    uint16_t in_channels;                  // Input channels (C for layer 0).
    uint16_t out_channels;                 // Output channels.
    uint8_t kernel;                        // Taps over time.
    uint8_t stride;                        // Input samples per output.
    uint8_t activation;                    // WSM_ACTIVATION_*.
    const int8_t *weight;                  // int8 [out][kernel][in].
    const uint8_t *bias;                   // int32 [out], accumulator units.
    const uint8_t *multiplier;             // int32 [out], requantization mantissa.
    const uint8_t *shift;                  // u8 [out], requantization shift.
    float output_scale;                    // Real value of one output step.
    const uint8_t *weight_f32;             // f32 [out][kernel][in], or NULL.
    const uint8_t *bias_f32;               // f32 [out], or NULL.
} wsm_layer_t;

// One GRU weight block (input-to-hidden or hidden-to-hidden), rows in r, z, n order.
typedef struct {
    const int8_t *weight;                  // int8 [3H][cols].
    const uint8_t *bias;                   // int32 [3H].
    const uint8_t *multiplier;             // int32 [3H].
    const uint8_t *shift;                  // u8 [3H].
    const uint8_t *weight_f32;             // f32 [3H][cols], or NULL.
    const uint8_t *bias_f32;               // f32 [3H], or NULL.
} wsm_gru_block_t;

typedef struct {
    const uint8_t *data;                   // Start of the package (4-byte aligned).
    uint32_t size;                         // Package size in bytes.
    const uint8_t *sha256;                 // The 32-byte trailer.
    char model_id[WSM_MAX_ID_LEN + 1];     // NUL-terminated copy of IDENTITY.
    const char *metadata;                  // METADATA JSON (not NUL-terminated), or NULL.
    uint32_t metadata_len;                 // METADATA length in bytes.

    // INPUT
    uint16_t csi_len;                      // Raw CSI bytes per frame.
    uint16_t channels;                     // Subcarriers used (C).
    uint8_t wifi_band;                     // WSM_BAND_*.
    uint8_t wifi_channel;                  // 0 = not checked.
    uint8_t bandwidth_mhz;                 // 0 = not checked.
    uint32_t sample_period_us;             // Uniform grid period.
    uint32_t gap_us;                       // Longer intervals start a new segment.
    uint16_t trim_samples;                 // Band-pass start-up discarded per segment.
    const uint8_t *subcarriers;            // u16 [C] amplitude indices.

    // FILTER
    uint8_t hampel_half_window;            // h; window 2h + 1, 0 = off.
    uint8_t sos_sections;                  // S.
    float hampel_sigmas;                   // Outlier threshold in MAD units.
    float hampel_min_scale;                // Lower bound of the scaled MAD.
    const uint8_t *sos;                    // f32 [S][6].
    const uint8_t *zi;                     // f32 [S][2].

    // NETWORK
    uint8_t arch;                          // WSM_ARCH_CNN_GRU.
    uint8_t layer_count;                   // Front-end layers, including the mix layer.
    uint16_t gru_hidden;                   // H.
    uint16_t gru_input;                    // I: last front-end layer's out_channels.
    uint16_t window_steps;                 // T: front-end steps per window.
    uint16_t hop_steps;                    // Front-end steps between windows.
    uint32_t total_stride;                 // Product of the front-end strides.
    float input_scale;                     // Network input = q * input_scale.
    wsm_layer_t layers[WSM_MAX_LAYERS];    // Front-end layers.
    wsm_gru_block_t gru_ih;                // Input-to-hidden weights.
    wsm_gru_block_t gru_hh;                // Hidden-to-hidden weights.
    const int8_t *w_out;                   // int8 [H].
    float w_out_scale;                     // Real value of one w_out step.
    float out_bias;                        // Output bias (real).
    bool has_float;                        // NETWORK_F32 present.
    const uint8_t *w_out_f32;              // f32 [H], or NULL.
    float out_bias_f32;                    // Float output bias.

    // POSTPROCESS
    float threshold_probability;           // Reporting only.
    float threshold_logit;                 // A window votes for a fall at or above this.
    uint8_t votes_needed;                  // Votes for an alarm...
    uint8_t votes_window;                  // ...among this many recent windows.
    uint32_t refractory_ms;                // Minimum time between alarms.
    float gate_threshold;                  // NaN = motion gate off.
    float stillness_threshold;             // NaN = severity always unknown.
    uint16_t energy_window;                // Trailing variance window (samples).
    uint16_t severity_window;              // Samples assessed after an alarm.
    uint16_t severity_min;                 // Fewer samples give an unknown severity.
} wsm_package_t;

// Parse and validate a package. On success `package` describes it; on failure its
// content is unspecified.
wsm_status_t wsm_parse(const uint8_t *data, uint32_t size, wsm_package_t *package);

// Short name of a status, for logs.
const char *wsm_status_name(wsm_status_t status);

// Little-endian readers for the raw arrays referenced by wsm_package_t.
uint16_t wsm_read_u16(const uint8_t *p);
uint32_t wsm_read_u32(const uint8_t *p);
int32_t wsm_read_i32(const uint8_t *p);
float wsm_read_f32(const uint8_t *p);
