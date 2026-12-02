#pragma once

// Setup requests over the USB cable when telemetry (the collector protocol) is not running:
// in setup, and in production builds. The log stays readable on the same port, because the
// computer skips everything that is not a frame (docs/protocol.md).

#include "esp_err.h"

// Install the USB driver and answer PROVISION frames. Call once, instead of telemetry_start.
esp_err_t usb_link_start(void);
