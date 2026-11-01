#pragma once

// Periodic ICMP traffic used to keep the link active and produce repeatable
// network activity while CSI samples are collected.

#include <stdint.h>
#include "esp_err.h"
#include "esp_netif_ip_addr.h"

typedef struct
{
    uint32_t replies;                              // Number of successful ping replies.
    uint32_t timeouts;                             // Number of ping timeouts.
} traffic_generator_stats_t;

// Start an indefinite ping session against the supplied IPv4 target.
esp_err_t traffic_generator_start(const esp_ip4_addr_t *target); // IPv4 address to ping repeatedly.

// Stop and release the active ping session.
esp_err_t traffic_generator_stop(void);

// Read the cumulative ping success and timeout counters.
traffic_generator_stats_t traffic_generator_get_stats(void);
