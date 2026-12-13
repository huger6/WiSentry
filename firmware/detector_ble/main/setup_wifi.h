#pragma once

// Wi-Fi during setup: joins a network only to test it. Unlike csi_receiver's
// wifi_connection, it starts without credentials, stores none, and lets the radio sleep
// between frames, which ESP-IDF requires while BLE is on.

#include <stdbool.h>
#include <stdint.h>
#include "esp_err.h"
#include "prov_protocol.h"

typedef struct {
    uint8_t ipv4[4];                           // Network order.
    int8_t rssi;                               // dBm.
    uint8_t channel;
} setup_wifi_link_t;

// Start the radio without joining a network. Needs the default event loop.
esp_err_t setup_wifi_start(bool only_5ghz);

// Join a network and wait for an IP address. Returns PROV_WIFI_ERROR_NONE on success.
prov_wifi_error_t setup_wifi_join(const char *ssid, const char *password, uint32_t timeout_ms);

// Leave the network, to give the radio to BLE.
void setup_wifi_leave(void);

// Describe the current connection. False when there is none.
bool setup_wifi_get_link(setup_wifi_link_t *link);
