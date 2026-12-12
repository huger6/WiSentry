#include "model_package.h"

#include <math.h>
#include <stddef.h>
#include <string.h>

typedef struct {
    const uint8_t *payload;                // Section payload.
    uint32_t length;                       // Payload bytes, without padding.
    bool present;                          // Seen in the package.
} section_t;

// Hands out consecutive 4-byte aligned slices of a section payload.
typedef struct {
    const uint8_t *base;                   // Payload start.
    uint32_t length;                       // Payload length.
    uint32_t offset;                       // Next free byte.
    bool overflow;                         // A slice did not fit.
} cursor_t;

uint16_t wsm_read_u16(const uint8_t *p) { return (uint16_t)(p[0] | (p[1] << 8)); }

uint32_t wsm_read_u32(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) | ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

int32_t wsm_read_i32(const uint8_t *p) { return (int32_t)wsm_read_u32(p); }

float wsm_read_f32(const uint8_t *p)
{
    uint32_t bits = wsm_read_u32(p);       // Raw IEEE 754 bits.
    float value;                           // Reinterpreted value.
    memcpy(&value, &bits, sizeof(value));
    return value;
}

const char *wsm_status_name(wsm_status_t status)
{
    switch (status) {
    case WSM_OK: return "ok";
    case WSM_ERR_ARGUMENT: return "argument";
    case WSM_ERR_SIZE: return "size";
    case WSM_ERR_MAGIC: return "magic";
    case WSM_ERR_VERSION: return "version";
    case WSM_ERR_SECTION: return "section";
    case WSM_ERR_LENGTH: return "length";
    case WSM_ERR_LIMIT: return "limit";
    case WSM_ERR_UNSUPPORTED: return "unsupported";
    case WSM_ERR_ARENA: return "arena";
    }
    return "unknown";
}

static uint32_t align4(uint32_t value) { return (value + 3u) & ~3u; }

static const uint8_t *take(cursor_t *cursor, uint32_t bytes)
{
    uint32_t start = align4(cursor->offset); // Every tensor starts 4-byte aligned.
    if (start > cursor->length || bytes > cursor->length - start) {
        cursor->overflow = true;
        return NULL;
    }
    cursor->offset = start + bytes;
    return cursor->base + start;
}

static bool positive_finite(float value) { return isfinite(value) && value > 0.0f; }

// NaN disables the threshold; otherwise it must be a finite, non-negative energy.
static bool optional_threshold(float value) { return isnan(value) || (isfinite(value) && value >= 0.0f); }

static bool shifts_valid(const uint8_t *shift, uint32_t count)
{
    for (uint32_t i = 0; i < count; ++i)
        if (shift[i] < WSM_MIN_SHIFT || shift[i] > WSM_MAX_SHIFT)
            return false;
    return true;
}

static bool multipliers_valid(const uint8_t *multiplier, uint32_t count)
{
    for (uint32_t i = 0; i < count; ++i)
        if (wsm_read_i32(multiplier + 4u * i) < 0)
            return false;
    return true;
}

static bool floats_finite(const uint8_t *values, uint32_t count)
{
    for (uint32_t i = 0; i < count; ++i)
        if (!isfinite(wsm_read_f32(values + 4u * i)))
            return false;
    return true;
}

static wsm_status_t parse_identity(const section_t *section, wsm_package_t *package)
{
    const uint8_t *p = section->payload;   // IDENTITY payload.
    if (section->length < 1)
        return WSM_ERR_LENGTH;
    uint8_t id_len = p[0];                 // Model identifier length.
    if (id_len < 1 || id_len > WSM_MAX_ID_LEN)
        return WSM_ERR_LIMIT;
    if (section->length != 1u + id_len)
        return WSM_ERR_LENGTH;
    for (uint8_t i = 0; i < id_len; ++i) {
        char c = (char)p[1 + i];           // One identifier character.
        bool allowed = (c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z') || (c >= '0' && c <= '9') ||
                       c == '.' || c == '_' || c == '-';
        if (!allowed)
            return WSM_ERR_LIMIT;
        package->model_id[i] = c;
    }
    package->model_id[id_len] = '\0';
    return WSM_OK;
}

static wsm_status_t parse_input(const section_t *section, wsm_package_t *package)
{
    const uint8_t *p = section->payload;   // INPUT payload.
    if (section->length < WSM_INPUT_FIXED_SIZE)
        return WSM_ERR_LENGTH;
    package->csi_len = wsm_read_u16(p);
    package->channels = wsm_read_u16(p + 2);
    package->wifi_band = p[4];
    package->wifi_channel = p[5];
    package->bandwidth_mhz = p[6];
    package->sample_period_us = wsm_read_u32(p + 8);
    package->gap_us = wsm_read_u32(p + 12);
    package->trim_samples = wsm_read_u16(p + 16);
    package->subcarriers = p + WSM_INPUT_FIXED_SIZE;
    if (package->channels < 1 || package->channels > WSM_MAX_CHANNELS)
        return WSM_ERR_LIMIT;
    if (section->length != WSM_INPUT_FIXED_SIZE + 2u * package->channels)
        return WSM_ERR_LENGTH;
    if (package->csi_len < 2 || package->csi_len > WSM_MAX_CSI_LEN || (package->csi_len & 1u) ||
        package->wifi_band > WSM_BAND_5G || package->sample_period_us == 0 ||
        package->gap_us <= package->sample_period_us)
        return WSM_ERR_LIMIT;
    for (uint16_t c = 0; c < package->channels; ++c)
        if (wsm_read_u16(package->subcarriers + 2u * c) >= package->csi_len / 2u)
            return WSM_ERR_LIMIT;
    return WSM_OK;
}

static wsm_status_t parse_filter(const section_t *section, wsm_package_t *package)
{
    const uint8_t *p = section->payload;   // FILTER payload.
    if (section->length < WSM_FILTER_FIXED_SIZE)
        return WSM_ERR_LENGTH;
    package->hampel_half_window = p[0];
    package->sos_sections = p[1];
    package->hampel_sigmas = wsm_read_f32(p + 4);
    package->hampel_min_scale = wsm_read_f32(p + 8);
    package->sos = p + WSM_FILTER_FIXED_SIZE;
    package->zi = package->sos + 24u * package->sos_sections;
    if (package->sos_sections < 1 || package->sos_sections > WSM_MAX_SOS_SECTIONS ||
        package->hampel_half_window > WSM_MAX_HAMPEL_HALF)
        return WSM_ERR_LIMIT;
    if (section->length != WSM_FILTER_FIXED_SIZE + 32u * package->sos_sections)
        return WSM_ERR_LENGTH;
    if (!positive_finite(package->hampel_sigmas) || !isfinite(package->hampel_min_scale) ||
        package->hampel_min_scale < 0.0f || !floats_finite(package->sos, 8u * package->sos_sections))
        return WSM_ERR_LIMIT;
    for (uint8_t s = 0; s < package->sos_sections; ++s)
        if (wsm_read_f32(package->sos + 24u * s + 12u) != 1.0f) // a0 must be normalized.
            return WSM_ERR_LIMIT;
    return WSM_OK;
}

static void take_gru_block(cursor_t *cursor, wsm_gru_block_t *block, uint32_t rows, uint32_t cols)
{
    block->weight = (const int8_t *)take(cursor, rows * cols);
    block->bias = take(cursor, 4u * rows);
    block->multiplier = take(cursor, 4u * rows);
    block->shift = take(cursor, rows);
}

static bool gru_block_valid(const wsm_gru_block_t *block, uint32_t rows)
{
    return shifts_valid(block->shift, rows) && multipliers_valid(block->multiplier, rows);
}

static wsm_status_t parse_network(const section_t *section, wsm_package_t *package)
{
    const uint8_t *p = section->payload;   // NETWORK payload.
    if (section->length < WSM_NETWORK_FIXED_SIZE)
        return WSM_ERR_LENGTH;
    package->arch = p[0];
    package->layer_count = p[1];
    uint8_t gate_frac_bits = p[2];         // Fixed at 12 in format version 1.
    package->gru_hidden = wsm_read_u16(p + 4);
    package->window_steps = wsm_read_u16(p + 6);
    package->hop_steps = wsm_read_u16(p + 8);
    package->input_scale = wsm_read_f32(p + 12);
    if (package->arch != WSM_ARCH_CNN_GRU || gate_frac_bits != WSM_GATE_FRAC_BITS)
        return WSM_ERR_UNSUPPORTED;
    if (package->layer_count < 1 || package->layer_count > WSM_MAX_LAYERS ||
        package->gru_hidden < 1 || package->gru_hidden > WSM_MAX_HIDDEN ||
        package->window_steps < 1 || package->window_steps > WSM_MAX_WINDOW_STEPS ||
        package->hop_steps < 1 || !positive_finite(package->input_scale))
        return WSM_ERR_LIMIT;

    uint32_t descriptors = WSM_NETWORK_FIXED_SIZE + WSM_LAYER_DESCRIPTOR_SIZE * package->layer_count;
    if (section->length < descriptors)
        return WSM_ERR_LENGTH;
    uint16_t in_channels = package->channels; // Layer 0 reads the C subcarriers.
    package->total_stride = 1;
    for (uint8_t l = 0; l < package->layer_count; ++l) {
        const uint8_t *d = p + WSM_NETWORK_FIXED_SIZE + WSM_LAYER_DESCRIPTOR_SIZE * l; // Descriptor.
        wsm_layer_t *layer = &package->layers[l];
        layer->in_channels = in_channels;
        layer->out_channels = wsm_read_u16(d);
        layer->kernel = d[2];
        layer->stride = d[3];
        layer->activation = d[4];
        if (layer->out_channels < 1 || layer->out_channels > WSM_MAX_LAYER_CHANNELS ||
            layer->kernel < 1 || layer->kernel > WSM_MAX_KERNEL ||
            layer->stride < 1 || layer->stride > WSM_MAX_STRIDE ||
            layer->activation > WSM_ACTIVATION_RELU)
            return WSM_ERR_LIMIT;
        package->total_stride *= layer->stride;
        in_channels = layer->out_channels;
    }
    package->gru_input = in_channels;

    cursor_t cursor = { p, section->length, descriptors, false }; // Tensor walker.
    for (uint8_t l = 0; l < package->layer_count; ++l) {
        wsm_layer_t *layer = &package->layers[l];
        uint32_t fan_in = (uint32_t)layer->in_channels * layer->kernel; // Weights per output.
        layer->weight = (const int8_t *)take(&cursor, layer->out_channels * fan_in);
        layer->bias = take(&cursor, 4u * layer->out_channels);
        layer->multiplier = take(&cursor, 4u * layer->out_channels);
        layer->shift = take(&cursor, layer->out_channels);
        const uint8_t *scale = take(&cursor, 4); // Output scale.
        if (cursor.overflow)
            return WSM_ERR_LENGTH;
        layer->output_scale = wsm_read_f32(scale);
        layer->weight_f32 = NULL;
        layer->bias_f32 = NULL;
        if (!positive_finite(layer->output_scale) || !shifts_valid(layer->shift, layer->out_channels) ||
            !multipliers_valid(layer->multiplier, layer->out_channels))
            return WSM_ERR_LIMIT;
    }

    uint32_t rows = 3u * package->gru_hidden; // r, z and n rows.
    take_gru_block(&cursor, &package->gru_ih, rows, package->gru_input);
    take_gru_block(&cursor, &package->gru_hh, rows, package->gru_hidden);
    package->w_out = (const int8_t *)take(&cursor, package->gru_hidden);
    const uint8_t *tail = take(&cursor, 8);  // w_out_scale and out_bias.
    if (cursor.overflow || cursor.offset != section->length)
        return WSM_ERR_LENGTH;
    package->w_out_scale = wsm_read_f32(tail);
    package->out_bias = wsm_read_f32(tail + 4);
    if (!gru_block_valid(&package->gru_ih, rows) || !gru_block_valid(&package->gru_hh, rows) ||
        !positive_finite(package->w_out_scale) || !isfinite(package->out_bias))
        return WSM_ERR_LIMIT;
    return WSM_OK;
}

static wsm_status_t parse_network_f32(const section_t *section, wsm_package_t *package)
{
    cursor_t cursor = { section->payload, section->length, 0, false }; // Tensor walker.
    uint32_t floats = 0;                   // Values checked for finiteness.
    for (uint8_t l = 0; l < package->layer_count; ++l) {
        wsm_layer_t *layer = &package->layers[l];
        uint32_t count = (uint32_t)layer->out_channels * layer->in_channels * layer->kernel;
        layer->weight_f32 = take(&cursor, 4u * count);
        layer->bias_f32 = take(&cursor, 4u * layer->out_channels);
        floats += count + layer->out_channels;
    }
    uint32_t rows = 3u * package->gru_hidden; // r, z and n rows.
    package->gru_ih.weight_f32 = take(&cursor, 4u * rows * package->gru_input);
    package->gru_ih.bias_f32 = take(&cursor, 4u * rows);
    package->gru_hh.weight_f32 = take(&cursor, 4u * rows * package->gru_hidden);
    package->gru_hh.bias_f32 = take(&cursor, 4u * rows);
    package->w_out_f32 = take(&cursor, 4u * package->gru_hidden);
    const uint8_t *bias = take(&cursor, 4); // Float output bias.
    if (cursor.overflow || cursor.offset != section->length)
        return WSM_ERR_LENGTH;
    floats += rows * (package->gru_input + package->gru_hidden + 2u) + package->gru_hidden + 1u;
    if (!floats_finite(section->payload, floats)) // The section holds only floats.
        return WSM_ERR_LIMIT;
    package->out_bias_f32 = wsm_read_f32(bias);
    package->has_float = true;
    return WSM_OK;
}

static wsm_status_t parse_postprocess(const section_t *section, wsm_package_t *package)
{
    const uint8_t *p = section->payload;   // POSTPROCESS payload.
    if (section->length != WSM_POSTPROCESS_SIZE)
        return WSM_ERR_LENGTH;
    package->threshold_probability = wsm_read_f32(p);
    package->threshold_logit = wsm_read_f32(p + 4);
    package->votes_needed = p[8];
    package->votes_window = p[9];
    package->refractory_ms = wsm_read_u32(p + 12);
    package->gate_threshold = wsm_read_f32(p + 16);
    package->stillness_threshold = wsm_read_f32(p + 20);
    package->energy_window = wsm_read_u16(p + 24);
    package->severity_window = wsm_read_u16(p + 26);
    package->severity_min = wsm_read_u16(p + 28);
    if (!isfinite(package->threshold_logit) || !isfinite(package->threshold_probability) ||
        package->votes_needed < 1 || package->votes_needed > package->votes_window ||
        package->votes_window > WSM_MAX_VOTES || !optional_threshold(package->gate_threshold) ||
        !optional_threshold(package->stillness_threshold) || package->energy_window < 1 ||
        package->severity_window < 1)
        return WSM_ERR_LIMIT;
    return WSM_OK;
}

wsm_status_t wsm_parse(const uint8_t *data, uint32_t size, wsm_package_t *package)
{
    if (data == NULL || package == NULL || ((uintptr_t)data & 3u) != 0)
        return WSM_ERR_ARGUMENT;
    memset(package, 0, sizeof(*package));
    if (size < WSM_HEADER_SIZE + WSM_TRAILER_SIZE || size > WSM_MAX_PACKAGE_SIZE)
        return WSM_ERR_SIZE;
    if (data[0] != WSM_MAGIC_0 || data[1] != WSM_MAGIC_1 || data[2] != WSM_MAGIC_2 || data[3] != WSM_MAGIC_3)
        return WSM_ERR_MAGIC;
    if (wsm_read_u16(data + 4) != WSM_FORMAT_VERSION || wsm_read_u16(data + 6) != WSM_HEADER_SIZE)
        return WSM_ERR_VERSION;
    if (wsm_read_u32(data + 8) != size)
        return WSM_ERR_SIZE;

    section_t sections[WSM_SECTION_NETWORK_F32 + 1]; // Indexed by section type.
    memset(sections, 0, sizeof(sections));
    uint16_t count = wsm_read_u16(data + 12); // Sections announced in the header.
    uint32_t end = size - WSM_TRAILER_SIZE;  // Sections end where the trailer starts.
    uint32_t offset = WSM_HEADER_SIZE;       // Current section header.
    for (uint16_t i = 0; i < count; ++i) {
        if (offset > end || end - offset < WSM_SECTION_HEADER_SIZE)
            return WSM_ERR_SECTION;
        uint16_t type = wsm_read_u16(data + offset);       // Section type.
        uint32_t length = wsm_read_u32(data + offset + 4); // Payload length.
        uint32_t payload = offset + WSM_SECTION_HEADER_SIZE; // Payload offset.
        if (length > end - payload)
            return WSM_ERR_SECTION;
        if (type >= 1 && type <= WSM_SECTION_NETWORK_F32) {
            if (sections[type].present)
                return WSM_ERR_SECTION;
            sections[type] = (section_t){ data + payload, length, true };
        }
        offset = align4(payload + length);
        if (offset > end)
            return WSM_ERR_SECTION;
    }
    if (offset != end)
        return WSM_ERR_SECTION;
    static const uint8_t required[] = { WSM_SECTION_IDENTITY, WSM_SECTION_INPUT, WSM_SECTION_FILTER,
                                        WSM_SECTION_NETWORK, WSM_SECTION_POSTPROCESS };
    for (size_t i = 0; i < sizeof(required); ++i)
        if (!sections[required[i]].present)
            return WSM_ERR_SECTION;

    package->data = data;
    package->size = size;
    package->sha256 = data + end;
    if (sections[WSM_SECTION_METADATA].present) {
        package->metadata = (const char *)sections[WSM_SECTION_METADATA].payload;
        package->metadata_len = sections[WSM_SECTION_METADATA].length;
    }
    wsm_status_t status = parse_identity(&sections[WSM_SECTION_IDENTITY], package); // First failure wins.
    if (status == WSM_OK)
        status = parse_input(&sections[WSM_SECTION_INPUT], package);
    if (status == WSM_OK)
        status = parse_filter(&sections[WSM_SECTION_FILTER], package);
    if (status == WSM_OK)
        status = parse_network(&sections[WSM_SECTION_NETWORK], package);
    if (status == WSM_OK && sections[WSM_SECTION_NETWORK_F32].present)
        status = parse_network_f32(&sections[WSM_SECTION_NETWORK_F32], package);
    if (status == WSM_OK)
        status = parse_postprocess(&sections[WSM_SECTION_POSTPROCESS], package);
    return status;
}
