#pragma once

// Wi-Fi station lifecycle and connection metadata used by the firmware.

#include <stdint.h>
#include "esp_err.h"
#include "esp_netif_ip_addr.h"

// Start the station, wait for an IP address, and cache link information.
esp_err_t wifi_connection_start(uint32_t timeout_ms); // Maximum time to wait for an IP address.

// Copy the BSSID of the access point used by the current connection.
esp_err_t wifi_connection_get_bssid(uint8_t bssid[6]); // Destination buffer for the BSSID.

// Copy the gateway address used as the traffic-generator target.
esp_err_t wifi_connection_get_gateway(esp_ip4_addr_t *gateway); // Destination for the gateway.
