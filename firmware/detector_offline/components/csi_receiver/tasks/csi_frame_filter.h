#pragma once

#include <stdbool.h>
#include <stdint.h>

typedef struct
{
    bool hdr_valid;
    uint8_t type_subtype_key;
    bool accepted;
} csi_frame_classification_t;

// Decode and optionally filter an 802.11 header without retaining state.
// A missing header is fail-open so unknown frames cannot silence CSI capture.
static inline csi_frame_classification_t csi_classify_frame(
    const uint8_t *ieee80211_header, bool filter_enabled, uint8_t accepted_key)
{
    csi_frame_classification_t result = {
        .hdr_valid = ieee80211_header != NULL,
        .type_subtype_key = 0,
        .accepted = true,
    };
    if (ieee80211_header == NULL)
    {
        return result;
    }

    uint8_t frame_control_0 = ieee80211_header[0];
    uint8_t frame_type = (uint8_t)((frame_control_0 >> 2) & 0x03);
    uint8_t frame_subtype = (uint8_t)((frame_control_0 >> 4) & 0x0f);
    result.type_subtype_key = (uint8_t)((frame_type << 4) | frame_subtype);
    result.accepted = !filter_enabled || result.type_subtype_key == accepted_key;
    return result;
}
