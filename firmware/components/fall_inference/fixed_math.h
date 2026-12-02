#pragma once

// Fixed-point helpers of the quantized network (docs/model_package.md, "Quantized
// arithmetic"). Pure C; the numpy reference in ml_pipeline/training/quantize.py
// implements the same formulas bit for bit.

#include <stdint.h>

#define FIXED_TANH_TABLE_SIZE 513

// The 513-entry Q15 tanh table over inputs -8..8 (step 1/32).
extern const int16_t fixed_tanh_table[FIXED_TANH_TABLE_SIZE];

// (acc * multiplier + 2^(shift - 1)) >> shift with a 64-bit product; shift in [1, 62].
static inline int32_t fixed_requant(int32_t acc, int32_t multiplier, uint8_t shift)
{
    int64_t product = (int64_t)acc * multiplier + ((int64_t)1 << (shift - 1)); // Rounded product.
    int64_t value = product >> shift;      // Arithmetic shift on every supported compiler.
    if (value > INT32_MAX)
        return INT32_MAX;
    if (value < INT32_MIN)
        return INT32_MIN;
    return (int32_t)value;
}

static inline int16_t fixed_sat16(int32_t value)
{
    return (int16_t)(value > 32767 ? 32767 : (value < -32768 ? -32768 : value));
}

// tanh of a Q12 input, as Q15 in [-32767, 32767].
static inline int32_t fixed_tanh_q12(int32_t x)
{
    int32_t clamped = x > 32767 ? 32767 : (x < -32768 ? -32768 : x); // Inputs -8..8.
    uint32_t u = (uint32_t)(clamped + 32768); // 0..65535.
    uint32_t i = u >> 7;                   // Table index 0..511.
    int32_t f = (int32_t)(u & 127u);       // Interpolation fraction (1/128 steps).
    int32_t a = fixed_tanh_table[i];       // Left table value.
    int32_t b = fixed_tanh_table[i + 1];   // Right table value.
    return a + (((b - a) * f + 64) >> 7);
}

// sigmoid of a Q12 input, as Q15 in [0, 32767].
static inline int32_t fixed_sigmoid_q12(int32_t x)
{
    return (32768 + fixed_tanh_q12(x >> 1)) >> 1;
}
