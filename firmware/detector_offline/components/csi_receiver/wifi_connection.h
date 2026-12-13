#pragma once

// Wi-Fi station lifecycle and connection metadata used by the firmware. The station keeps
// reconnecting on its own; every time it obtains an IP address the link callback receives
// the access point's BSSID and the gateway, so CSI filtering and pings can follow a new AP.

#include <stdint.h>
#include <stdbool.h>
#include "esp_err.h"
#include "esp_netif_ip_addr.h"

typedef void (*wifi_link_callback_t)(const uint8_t bssid[6], esp_ip4_addr_t gateway);

// Called from the event task after each successful connection (set before starting).
void wifi_connection_set_link_callback(wifi_link_callback_t callback);

// Start the station and begin connecting; returns at once. `only_5ghz` restricts the band
// to 5 GHz (the model's band), so a dual-band router cannot move the receiver to 2.4 GHz.
esp_err_t wifi_connection_start(const char *ssid, const char *password, bool only_5ghz);

// Wait until the station has an IP address. Returns false on timeout (it keeps trying).
bool wifi_connection_wait(uint32_t timeout_ms);

// Copy the BSSID of the access point used by the current connection.
esp_err_t wifi_connection_get_bssid(uint8_t bssid[6]); // Destination buffer for the BSSID.
esp_err_t wifi_connection_get_gateway(esp_ip4_addr_t *gateway);
bool wifi_connection_is_connected(void);

// Signal strength and channel of the current connection.
esp_err_t wifi_connection_get_ap_info(int8_t *rssi, uint8_t *channel);

// ESP-IDF reason code of the last disconnection (0 if none).
uint8_t wifi_connection_last_reason(void);
