#pragma once

#include <stdint.h>
#include "sdkconfig.h"

// Static storage limits keep CSI capture independent of heap allocation.
#define CSI_POOL_SLOTS CONFIG_CSI_POOL_SLOTS
#define CSI_SLOT_PAYLOAD_MAX 1008

// A packet contains the protocol metadata and the signed I/Q sample bytes.
typedef struct {
    uint32_t sequence;                         // Capture sequence number.
    uint64_t timestamp_us;                     // Device timestamp selected for this packet.
    uint8_t channel;                           // Wi-Fi channel reported by the RX control block.
    int8_t rssi;                               // Received signal strength in dBm.
    uint16_t len;                              // Number of valid CSI bytes.
    int8_t csi_data[CSI_SLOT_PAYLOAD_MAX];     // Interleaved signed I/Q samples.
} csi_packet_t;
