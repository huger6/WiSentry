#include "lora_payload.h"

extern "C" void lora_payload_encode(uint8_t room_id, lora_event_type_t event_type,
                                   uint8_t confidence_percent, uint8_t output[3])
{
    output[0] = room_id;
    output[1] = static_cast<uint8_t>(event_type);
    output[2] = confidence_percent > 100 ? 100 : confidence_percent;
}

extern "C" uint8_t lora_payload_confidence_percent(float probability)
{
    if (!(probability > 0.0f))
        return 0;
    if (probability >= 1.0f)
        return 100;
    return static_cast<uint8_t>(probability * 100.0f + 0.5f);
}
