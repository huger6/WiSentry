#pragma once

#include <stdint.h>
#include "esp_err.h"
#include "esp_netif_ip_addr.h"

typedef struct
{
    uint32_t replies;
    uint32_t timeouts;
} traffic_generator_stats_t;

esp_err_t traffic_generator_start(const esp_ip4_addr_t *target);
esp_err_t traffic_generator_stop(void);
// Point the pings at a new gateway (after a reconnection to another access point).
esp_err_t traffic_generator_restart(const esp_ip4_addr_t *target);
traffic_generator_stats_t traffic_generator_get_stats(void);
void traffic_generator_reset_stats(void);
void traffic_generator_pause_counting(void);
void traffic_generator_resume_counting(void);
