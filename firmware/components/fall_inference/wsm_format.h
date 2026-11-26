#pragma once

// Constants of the model package format (docs/model_package.md). The Python writer in
// ml_pipeline/training/package.py mirrors them; tests/test_firmware_inference.py checks
// that both sides agree. Keep every value a plain integer #define so the test can parse it.

#define WSM_MAGIC_0 0x57                 // 'W'
#define WSM_MAGIC_1 0x53                 // 'S'
#define WSM_MAGIC_2 0x4D                 // 'M'
#define WSM_MAGIC_3 0x50                 // 'P'
#define WSM_FORMAT_VERSION 1
#define WSM_HEADER_SIZE 32
#define WSM_SECTION_HEADER_SIZE 8
#define WSM_TRAILER_SIZE 32               // SHA-256 of everything before it.
#define WSM_MAX_PACKAGE_SIZE 262144       // Size of the `model` partition.

#define WSM_SECTION_IDENTITY 1
#define WSM_SECTION_METADATA 2
#define WSM_SECTION_INPUT 3
#define WSM_SECTION_FILTER 4
#define WSM_SECTION_NETWORK 5
#define WSM_SECTION_POSTPROCESS 6
#define WSM_SECTION_NETWORK_F32 7         // Optional float reference weights.

#define WSM_ARCH_CNN_GRU 1
#define WSM_ACTIVATION_NONE 0
#define WSM_ACTIVATION_RELU 1
#define WSM_BAND_ANY 0
#define WSM_BAND_2G4 1
#define WSM_BAND_5G 2

#define WSM_INPUT_FIXED_SIZE 20
#define WSM_FILTER_FIXED_SIZE 12
#define WSM_NETWORK_FIXED_SIZE 16
#define WSM_LAYER_DESCRIPTOR_SIZE 8
#define WSM_POSTPROCESS_SIZE 32

#define WSM_MAX_ID_LEN 47
#define WSM_MAX_CSI_LEN 1008
#define WSM_MAX_CHANNELS 64
#define WSM_MAX_HAMPEL_HALF 7
#define WSM_MAX_SOS_SECTIONS 8
#define WSM_MAX_LAYERS 4
#define WSM_MAX_LAYER_CHANNELS 64
#define WSM_MAX_KERNEL 15
#define WSM_MAX_STRIDE 4
#define WSM_MAX_HIDDEN 64
#define WSM_MAX_WINDOW_STEPS 128
#define WSM_MAX_VOTES 8
#define WSM_MIN_SHIFT 1
#define WSM_MAX_SHIFT 62
#define WSM_GATE_FRAC_BITS 12             // Q12 gate pre-activations (version 1 only).
