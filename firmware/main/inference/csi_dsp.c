#include "csi_dsp.h"

#include <math.h>
#include <string.h>

void csi_dsp_layout(csi_dsp_t *dsp, const wsm_package_t *package, inference_arena_t *arena)
{
    size_t c = package->channels;          // Subcarriers used.
    size_t s = package->sos_sections;      // Band-pass sections.
    size_t w = 2u * package->hampel_half_window + 1u; // Hampel window length.
    dsp->subcarriers = inference_arena_alloc(arena, c * sizeof(uint16_t));
    dsp->sos = inference_arena_alloc(arena, s * 6u * sizeof(float));
    dsp->zi = inference_arena_alloc(arena, s * 2u * sizeof(float));
    dsp->prev = inference_arena_alloc(arena, c * sizeof(float));
    dsp->cur = inference_arena_alloc(arena, c * sizeof(float));
    dsp->grid = inference_arena_alloc(arena, c * sizeof(float));
    dsp->ring = inference_arena_alloc(arena, w * c * sizeof(float));
    dsp->window = inference_arena_alloc(arena, w * sizeof(float));
    dsp->hampel_out = inference_arena_alloc(arena, c * sizeof(float));
    dsp->out = inference_arena_alloc(arena, c * sizeof(float));
    dsp->state = inference_arena_alloc(arena, c * s * 2u * sizeof(float));
}

void csi_dsp_init(csi_dsp_t *dsp, const wsm_package_t *package, csi_dsp_sample_fn on_sample,
                  csi_dsp_break_fn on_break, void *context)
{
    dsp->channels = package->channels;
    dsp->csi_len = package->csi_len;
    dsp->trim = package->trim_samples;
    dsp->half = package->hampel_half_window;
    dsp->sections = package->sos_sections;
    dsp->period_us = package->sample_period_us;
    dsp->gap_us = package->gap_us;
    dsp->sigmas = package->hampel_sigmas;
    dsp->min_scale = package->hampel_min_scale;
    for (uint16_t c = 0; c < dsp->channels; ++c)
        dsp->subcarriers[c] = wsm_read_u16(package->subcarriers + 2u * c);
    for (uint32_t i = 0; i < 6u * dsp->sections; ++i)
        dsp->sos[i] = wsm_read_f32(package->sos + 4u * i);
    for (uint32_t i = 0; i < 2u * dsp->sections; ++i)
        dsp->zi[i] = wsm_read_f32(package->zi + 4u * i);
    dsp->on_sample = on_sample;
    dsp->on_break = on_break;
    dsp->context = context;
    dsp->in_segment = false;
    dsp->pushed = 0;
    dsp->filtered = 0;
    dsp->ring_pos = 0;
    memset(&dsp->stats, 0, sizeof(dsp->stats));
}

static void end_segment(csi_dsp_t *dsp)
{
    dsp->in_segment = false;
    dsp->pushed = 0;
    dsp->filtered = 0;
    dsp->ring_pos = 0;
    ++dsp->stats.breaks;
    if (dsp->on_break)
        dsp->on_break(dsp->context);
}

// Causal band-pass (direct form II transposed, as scipy.signal.sosfilt), then the trim.
static void bandpass(csi_dsp_t *dsp, const float *x, uint64_t t_us)
{
    uint16_t channels = dsp->channels;     // Subcarriers used.
    uint8_t sections = dsp->sections;      // Band-pass sections.
    if (dsp->filtered == 0) {
        // State for a constant input equal to the first sample (sosfilt_zi * x0).
        for (uint16_t c = 0; c < channels; ++c)
            for (uint8_t s = 0; s < sections; ++s) {
                float *z = &dsp->state[((size_t)c * sections + s) * 2u]; // Section state.
                z[0] = dsp->zi[2u * s] * x[c];
                z[1] = dsp->zi[2u * s + 1u] * x[c];
            }
    }
    for (uint16_t c = 0; c < channels; ++c) {
        float v = x[c];                    // Signal entering the next section.
        float *z = &dsp->state[(size_t)c * sections * 2u]; // This channel's states.
        for (uint8_t s = 0; s < sections; ++s, z += 2) {
            const float *k = &dsp->sos[6u * s]; // b0 b1 b2 a0 a1 a2.
            float y = k[0] * v + z[0];     // Section output.
            z[0] = k[1] * v - k[4] * y + z[1];
            z[1] = k[2] * v - k[5] * y;
            v = y;
        }
        dsp->out[c] = v;
    }
    ++dsp->filtered;
    if (dsp->filtered > dsp->trim) {
        ++dsp->stats.samples;
        if (dsp->on_sample)
            dsp->on_sample(dsp->context, dsp->out, t_us);
    }
}

static void sort_floats(float *values, uint32_t count)
{
    for (uint32_t i = 1; i < count; ++i) {
        float key = values[i];             // Value being inserted.
        uint32_t j = i;                    // Insertion position.
        while (j > 0 && values[j - 1] > key) {
            values[j] = values[j - 1];
            --j;
        }
        values[j] = key;
    }
}

// Centred Hampel filter. The first grid row of a segment is repeated h times in front of it
// (numpy's edge padding); each output is emitted once the h following rows have arrived.
static void push_grid(csi_dsp_t *dsp, const float *x, uint64_t t_us)
{
    uint16_t channels = dsp->channels;     // Subcarriers used.
    uint32_t h = dsp->half;                // Hampel half window.
    if (h == 0) {
        bandpass(dsp, x, t_us);
        return;
    }
    uint32_t w = 2u * h + 1u;              // Hampel window length.
    uint32_t copies = dsp->pushed == 0 ? h + 1u : 1u; // Edge padding at the segment start.
    for (uint32_t i = 0; i < copies; ++i) {
        memcpy(&dsp->ring[(size_t)dsp->ring_pos * channels], x, channels * sizeof(float));
        dsp->ring_pos = (uint8_t)((dsp->ring_pos + 1u) % w);
        ++dsp->pushed;
    }
    if (dsp->pushed < w)
        return;
    uint32_t centre = (dsp->ring_pos + w - 1u - h) % w; // Row pushed h rows ago.
    for (uint16_t c = 0; c < channels; ++c) {
        for (uint32_t r = 0; r < w; ++r)
            dsp->window[r] = dsp->ring[(size_t)r * channels + c];
        sort_floats(dsp->window, w);
        float median = dsp->window[h];     // Window median.
        for (uint32_t r = 0; r < w; ++r)
            dsp->window[r] = fabsf(dsp->ring[(size_t)r * channels + c] - median);
        sort_floats(dsp->window, w);
        float mad = 1.4826f * dsp->window[h]; // Scaled median absolute deviation.
        float scale = mad > dsp->min_scale ? mad : dsp->min_scale;
        float value = dsp->ring[(size_t)centre * channels + c]; // Sample being filtered.
        dsp->hampel_out[c] = fabsf(value - median) > dsp->sigmas * scale ? median : value;
    }
    bandpass(dsp, dsp->hampel_out, t_us - (uint64_t)h * dsp->period_us);
}

void csi_dsp_push(csi_dsp_t *dsp, uint64_t t_us, const int8_t *csi, uint16_t len)
{
    ++dsp->stats.frames;
    if (len != dsp->csi_len || csi == NULL) {
        ++dsp->stats.rejected_length;
        return;
    }
    for (uint16_t c = 0; c < dsp->channels; ++c) {
        int32_t imag = csi[2u * dsp->subcarriers[c]];      // ESP-IDF stores (imaginary, real).
        int32_t real = csi[2u * dsp->subcarriers[c] + 1u];
        dsp->cur[c] = sqrtf((float)(imag * imag + real * real)); // Exact integer, correctly rounded root.
    }
    if (dsp->in_segment) {
        if (t_us == dsp->last_t) {
            ++dsp->stats.duplicates;       // np.interp needs increasing times: keep the first.
            return;
        }
        if (t_us < dsp->last_t || t_us - dsp->last_t > dsp->gap_us)
            end_segment(dsp);
    }
    if (!dsp->in_segment) {
        // The grid starts at the segment's first timestamp, where it equals the sample.
        dsp->in_segment = true;
        dsp->last_t = t_us;
        dsp->next_grid_t = t_us + dsp->period_us;
        memcpy(dsp->prev, dsp->cur, dsp->channels * sizeof(float));
        push_grid(dsp, dsp->cur, t_us);
        return;
    }
    float span = (float)(t_us - dsp->last_t); // Interval to the previous frame (<= gap_us).
    while (dsp->next_grid_t <= t_us) {
        if (dsp->next_grid_t == t_us) {
            push_grid(dsp, dsp->cur, t_us); // np.interp returns the sample itself here.
        } else {
            float offset = (float)(dsp->next_grid_t - dsp->last_t); // Grid time after the previous frame.
            for (uint16_t c = 0; c < dsp->channels; ++c) {
                float slope = (dsp->cur[c] - dsp->prev[c]) / span; // Same operation order as np.interp.
                dsp->grid[c] = slope * offset + dsp->prev[c];
            }
            push_grid(dsp, dsp->grid, dsp->next_grid_t);
        }
        dsp->next_grid_t += dsp->period_us;
    }
    memcpy(dsp->prev, dsp->cur, dsp->channels * sizeof(float));
    dsp->last_t = t_us;
}

void csi_dsp_tick(csi_dsp_t *dsp, uint64_t now_us)
{
    if (dsp->in_segment && now_us > dsp->last_t && now_us - dsp->last_t > dsp->gap_us)
        end_segment(dsp);
}

void csi_dsp_break(csi_dsp_t *dsp)
{
    if (dsp->in_segment)
        end_segment(dsp);
}
