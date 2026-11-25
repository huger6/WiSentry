#include "fall_model.h"

#include <math.h>
#include <string.h>
#include "fixed_math.h"

// Float tensors start at 4-byte aligned package offsets and packages are loaded at 4-byte
// aligned addresses; telling the compiler lets memcpy become a single word load.
#if defined(__GNUC__) || defined(__clang__)
#define ALIGNED4(p) ((const uint8_t *)__builtin_assume_aligned((p), 4))
#else
#define ALIGNED4(p) (p)
#endif

static inline float load_f32(const uint8_t *base, size_t index)
{
    float value;                           // Little-endian IEEE 754 on every supported target.
    memcpy(&value, ALIGNED4(base) + 4u * index, sizeof(value));
    return value;
}

// Unrolled by four with independent sums: fewer branches and no chain of dependent adds.
// Integer addition is exact, so the result is identical to the simple loop (the exporter
// bounds every row's worst case below 2^31, which also bounds each partial sum).
static inline int32_t dot_i8_i16(const int8_t *w, const int16_t *x, uint32_t n)
{
    int32_t a0 = 0, a1 = 0, a2 = 0, a3 = 0; // Partial sums.
    uint32_t i = 0;                        // Next element.
    for (; i + 4u <= n; i += 4u) {
        a0 += (int32_t)w[i] * x[i];
        a1 += (int32_t)w[i + 1u] * x[i + 1u];
        a2 += (int32_t)w[i + 2u] * x[i + 2u];
        a3 += (int32_t)w[i + 3u] * x[i + 3u];
    }
    for (; i < n; ++i)
        a0 += (int32_t)w[i] * x[i];
    return (a0 + a1) + (a2 + a3);
}

static inline float dot_f32(const uint8_t *w, const float *x, uint32_t n)
{
    float acc = 0.0f;                      // Running sum.
    for (uint32_t i = 0; i < n; ++i)
        acc += load_f32(w, i) * x[i];
    return acc;
}

static inline int32_t sat_i32(int64_t value)
{
    return (int32_t)(value > INT32_MAX ? INT32_MAX : (value < INT32_MIN ? INT32_MIN : value));
}

static size_t element_size(fall_mode_t mode) { return mode == FALL_MODE_INT ? sizeof(int16_t) : sizeof(float); }

void fall_model_layout(fall_model_t *model, const wsm_package_t *package, fall_mode_t mode,
                       inference_arena_t *arena)
{
    size_t esize = element_size(mode);     // Activation element size.
    bool integer = mode == FALL_MODE_INT;  // Integer engine needs parameter copies.
    for (uint8_t l = 0; l < package->layer_count; ++l) {
        const wsm_layer_t *source = &package->layers[l];
        fall_layer_t *layer = &model->layers[l];
        if (integer) {
            layer->bias = inference_arena_alloc(arena, source->out_channels * sizeof(int32_t));
            layer->multiplier = inference_arena_alloc(arena, source->out_channels * sizeof(int32_t));
            layer->shift = inference_arena_alloc(arena, source->out_channels);
        }
        layer->history = inference_arena_alloc(arena, 2u * source->kernel * source->in_channels * esize);
        layer->output = inference_arena_alloc(arena, source->out_channels * esize);
    }
    if (integer)
        model->input = inference_arena_alloc(arena, package->channels * sizeof(int16_t));
    model->features = inference_arena_alloc(arena, (size_t)package->window_steps * package->gru_input * esize);
    size_t rows = 3u * package->gru_hidden; // r, z and n rows.
    if (integer) {
        model->b_ih = inference_arena_alloc(arena, rows * sizeof(int32_t));
        model->m_ih = inference_arena_alloc(arena, rows * sizeof(int32_t));
        model->s_ih = inference_arena_alloc(arena, rows);
        model->b_hh = inference_arena_alloc(arena, rows * sizeof(int32_t));
        model->m_hh = inference_arena_alloc(arena, rows * sizeof(int32_t));
        model->s_hh = inference_arena_alloc(arena, rows);
    }
    model->gi = inference_arena_alloc(arena, rows * (integer ? sizeof(int32_t) : sizeof(float)));
    model->gh = inference_arena_alloc(arena, rows * (integer ? sizeof(int32_t) : sizeof(float)));
    model->h = inference_arena_alloc(arena, package->gru_hidden * esize);
}

static void copy_i32(int32_t *target, const uint8_t *source, uint32_t count)
{
    for (uint32_t i = 0; i < count; ++i)
        target[i] = wsm_read_i32(source + 4u * i);
}

void fall_model_init(fall_model_t *model, const wsm_package_t *package, fall_mode_t mode)
{
    bool integer = mode == FALL_MODE_INT;  // Integer engine needs parameter copies.
    model->mode = mode;
    model->layer_count = package->layer_count;
    model->channels = package->channels;
    model->input_dim = package->gru_input;
    model->hidden = package->gru_hidden;
    model->steps = package->window_steps;
    model->hop = package->hop_steps;
    model->input_scale = package->input_scale;
    for (uint8_t l = 0; l < package->layer_count; ++l) {
        const wsm_layer_t *source = &package->layers[l];
        fall_layer_t *layer = &model->layers[l];
        layer->in = source->in_channels;
        layer->out = source->out_channels;
        layer->kernel = source->kernel;
        layer->stride = source->stride;
        layer->activation = source->activation;
        layer->weight = source->weight;
        layer->weight_f32 = source->weight_f32;
        layer->bias_f32 = source->bias_f32;
        if (integer) {
            copy_i32(layer->bias, source->bias, layer->out);
            copy_i32(layer->multiplier, source->multiplier, layer->out);
            memcpy(layer->shift, source->shift, layer->out);
        }
    }
    uint32_t rows = 3u * package->gru_hidden; // r, z and n rows.
    model->w_ih = package->gru_ih.weight;
    model->w_hh = package->gru_hh.weight;
    model->w_out = package->w_out;
    if (integer) {
        copy_i32(model->b_ih, package->gru_ih.bias, rows);
        copy_i32(model->m_ih, package->gru_ih.multiplier, rows);
        memcpy(model->s_ih, package->gru_ih.shift, rows);
        copy_i32(model->b_hh, package->gru_hh.bias, rows);
        copy_i32(model->m_hh, package->gru_hh.multiplier, rows);
        memcpy(model->s_hh, package->gru_hh.shift, rows);
    }
    model->out_step = package->w_out_scale / 32768.0f;
    model->out_bias = package->out_bias;
    model->w_ih_f32 = package->gru_ih.weight_f32;
    model->b_ih_f32 = package->gru_ih.bias_f32;
    model->w_hh_f32 = package->gru_hh.weight_f32;
    model->b_hh_f32 = package->gru_hh.bias_f32;
    model->w_out_f32 = package->w_out_f32;
    model->out_bias_f32 = package->out_bias_f32;
    fall_model_reset(model);
}

void fall_model_reset(fall_model_t *model)
{
    for (uint8_t l = 0; l < model->layer_count; ++l) {
        model->layers[l].pos = 0;
        model->layers[l].count = 0;
    }
    model->feature_pos = 0;
    model->feature_count = 0;
}

// One output of an integer layer from its last `kernel` inputs (oldest first).
static void layer_int(fall_layer_t *layer)
{
    const int16_t *window = (const int16_t *)layer->history + (size_t)layer->pos * layer->in;
    uint32_t fan_in = (uint32_t)layer->kernel * layer->in; // Weights per output.
    int16_t *out = layer->output;
    for (uint16_t o = 0; o < layer->out; ++o) {
        int32_t acc = layer->bias[o] + dot_i8_i16(layer->weight + (size_t)o * fan_in, window, fan_in);
        int16_t value = fixed_sat16(fixed_requant(acc, layer->multiplier[o], layer->shift[o]));
        out[o] = (layer->activation == WSM_ACTIVATION_RELU && value < 0) ? 0 : value;
    }
}

static void layer_float(fall_layer_t *layer)
{
    const float *window = (const float *)layer->history + (size_t)layer->pos * layer->in;
    uint32_t fan_in = (uint32_t)layer->kernel * layer->in; // Weights per output.
    float *out = layer->output;
    for (uint16_t o = 0; o < layer->out; ++o) {
        float acc = load_f32(layer->bias_f32, o) +
                    dot_f32(layer->weight_f32 + 4u * (size_t)o * fan_in, window, fan_in);
        out[o] = (layer->activation == WSM_ACTIVATION_RELU && acc < 0.0f) ? 0.0f : acc;
    }
}

// Store one input of layer `index`; when the layer is due, compute it and feed the next
// layer, or the feature ring after the last one. Returns true when a window is due.
static bool push_layer(fall_model_t *model, uint8_t index, const void *input)
{
    fall_layer_t *layer = &model->layers[index];
    size_t row = (size_t)layer->in * element_size(model->mode); // Bytes per input vector.
    uint8_t *history = layer->history;
    memcpy(history + (size_t)layer->pos * row, input, row);
    memcpy(history + (size_t)(layer->pos + layer->kernel) * row, input, row);
    layer->pos = (uint8_t)((layer->pos + 1u) % layer->kernel);
    ++layer->count;
    if (layer->count < layer->kernel || (layer->count - layer->kernel) % layer->stride != 0)
        return false;
    if (model->mode == FALL_MODE_INT)
        layer_int(layer);
    else
        layer_float(layer);
    if (index + 1u < model->layer_count)
        return push_layer(model, (uint8_t)(index + 1u), layer->output);

    size_t feature_row = (size_t)model->input_dim * element_size(model->mode); // Bytes per feature.
    memcpy((uint8_t *)model->features + (size_t)model->feature_pos * feature_row, layer->output, feature_row);
    model->feature_pos = (uint16_t)(model->feature_pos + 1u == model->steps ? 0u : model->feature_pos + 1u);
    ++model->feature_count;
    return model->feature_count >= model->steps && (model->feature_count - model->steps) % model->hop == 0;
}

static int16_t quantize_input(float x, float scale)
{
    float value = floorf(x / scale + 0.5f); // Round half up.
    if (!(value >= -32768.0f))             // Also catches NaN.
        return -32768;
    if (value > 32767.0f)
        return 32767;
    return (int16_t)value;
}

bool fall_model_push(fall_model_t *model, const float *x)
{
    if (model->mode == FALL_MODE_FLOAT)
        return push_layer(model, 0, x);
    int16_t *q = model->input;             // Quantized network input.
    for (uint16_t c = 0; c < model->channels; ++c)
        q[c] = quantize_input(x[c], model->input_scale);
    return push_layer(model, 0, q);
}

bool fall_model_push_quantized(fall_model_t *model, const int16_t *q)
{
    if (model->mode != FALL_MODE_INT)
        return false;
    return push_layer(model, 0, q);
}

static float window_int(fall_model_t *model)
{
    uint16_t hidden = model->hidden;       // H.
    uint16_t inputs = model->input_dim;    // I.
    uint32_t rows = 3u * hidden;           // r, z and n rows.
    int32_t *gi = model->gi;               // Q12 input-to-hidden pre-activations.
    int32_t *gh = model->gh;               // Q12 hidden-to-hidden pre-activations.
    int16_t *h = model->h;                 // Q15 hidden state.
    memset(h, 0, hidden * sizeof(int16_t));
    uint16_t index = model->feature_pos;   // Oldest feature of the window.
    for (uint16_t t = 0; t < model->steps; ++t) {
        const int16_t *x = (const int16_t *)model->features + (size_t)index * inputs;
        index = (uint16_t)(index + 1u == model->steps ? 0u : index + 1u);
        for (uint32_t r = 0; r < rows; ++r)
            gi[r] = fixed_requant(model->b_ih[r] + dot_i8_i16(model->w_ih + (size_t)r * inputs, x, inputs),
                                  model->m_ih[r], model->s_ih[r]);
        for (uint32_t r = 0; r < rows; ++r)
            gh[r] = fixed_requant(model->b_hh[r] + dot_i8_i16(model->w_hh + (size_t)r * hidden, h, hidden),
                                  model->m_hh[r], model->s_hh[r]);
        for (uint16_t j = 0; j < hidden; ++j) {
            int32_t reset = fixed_sigmoid_q12(sat_i32((int64_t)gi[j] + gh[j]));            // Q15.
            int32_t update = fixed_sigmoid_q12(sat_i32((int64_t)gi[hidden + j] + gh[hidden + j])); // Q15.
            int64_t gated = ((int64_t)reset * gh[2u * hidden + j]) >> 15;                    // Q12.
            int32_t candidate = fixed_tanh_q12(sat_i32((int64_t)gi[2u * hidden + j] + gated)); // Q15.
            int64_t next = candidate + (((int64_t)update * (h[j] - candidate)) >> 15);      // Q15.
            h[j] = (int16_t)(next > 32767 ? 32767 : (next < -32767 ? -32767 : next));
        }
    }
    int32_t acc = dot_i8_i16(model->w_out, h, hidden); // Output accumulator.
    return (float)acc * model->out_step + model->out_bias;
}

static float sigmoidf(float x) { return 1.0f / (1.0f + expf(-x)); }

static float window_float(fall_model_t *model)
{
    uint16_t hidden = model->hidden;       // H.
    uint16_t inputs = model->input_dim;    // I.
    uint32_t rows = 3u * hidden;           // r, z and n rows.
    float *gi = model->gi;                 // Input-to-hidden pre-activations.
    float *gh = model->gh;                 // Hidden-to-hidden pre-activations.
    float *h = model->h;                   // Hidden state.
    for (uint16_t j = 0; j < hidden; ++j)
        h[j] = 0.0f;
    uint16_t index = model->feature_pos;   // Oldest feature of the window.
    for (uint16_t t = 0; t < model->steps; ++t) {
        const float *x = (const float *)model->features + (size_t)index * inputs;
        index = (uint16_t)(index + 1u == model->steps ? 0u : index + 1u);
        for (uint32_t r = 0; r < rows; ++r)
            gi[r] = load_f32(model->b_ih_f32, r) + dot_f32(model->w_ih_f32 + 4u * (size_t)r * inputs, x, inputs);
        for (uint32_t r = 0; r < rows; ++r)
            gh[r] = load_f32(model->b_hh_f32, r) + dot_f32(model->w_hh_f32 + 4u * (size_t)r * hidden, h, hidden);
        for (uint16_t j = 0; j < hidden; ++j) {
            float reset = sigmoidf(gi[j] + gh[j]);
            float update = sigmoidf(gi[hidden + j] + gh[hidden + j]);
            float candidate = tanhf(gi[2u * hidden + j] + reset * gh[2u * hidden + j]);
            h[j] = (1.0f - update) * candidate + update * h[j];
        }
    }
    return dot_f32(model->w_out_f32, h, hidden) + model->out_bias_f32;
}

float fall_model_window_logit(fall_model_t *model)
{
    return model->mode == FALL_MODE_INT ? window_int(model) : window_float(model);
}
