#pragma once

// Connects the setup messages (components/provisioning) to the hardware: configuration,
// Wi-Fi test, model and firmware uploads, restarts. BLE and USB both end up here, and a
// lock makes them take turns.

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include "esp_err.h"
#include "prov_protocol.h"

// Outside setup (setup_mode false) only a few USB requests work; see prov_protocol.c.
// `root_code`: the test code is accepted, so BLE may also read the label code.
esp_err_t setup_service_start(bool setup_mode, bool root_code);

// Answer one request. Returns the response length. Runs in the caller's task and can take
// about 2 s when an upload finishes.
size_t setup_service_handle(prov_transport_t transport, const uint8_t *request, size_t length,
                            uint8_t *response, size_t capacity);

// The same for USB frames (telemetry_provision_handler_t).
size_t setup_service_handle_usb(const uint8_t *request, size_t length, uint8_t *response, size_t capacity);

// Setup only: try the stored network in the background. When it works, the receiver restarts
// and detects again. Does nothing while a configuration is being tested.
void setup_service_probe_wifi(void);

// Setup only: a Wi-Fi network is stored, so the receiver may leave setup on its own.
bool setup_service_configured(void);

// Setup only: a Wi-Fi test is running.
bool setup_service_connecting(void);

// Milliseconds since the last request (or since the service started).
uint32_t setup_service_idle_ms(void);
