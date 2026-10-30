#pragma once

#include <stdint.h>

typedef struct
{
    uint16_t channel;
    uint16_t len;
    int8_t *csi_data;
} csi_packet_t;
