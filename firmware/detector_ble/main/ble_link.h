#pragma once

// Setup requests over Bluetooth Low Energy (docs/provisioning.md). ESP-IDF's protocomm
// provides the service, the proof of the label code (Security 1) and the encryption; the
// requests inside go to setup_service.

#include <stdbool.h>
#include "esp_err.h"

// Start advertising as WiSentry-XXXXXX. `label_code` must stay valid. Needs the default
// event loop and the Wi-Fi power save of setup_wifi.
// `root_code`: also accept the test code (PROV_ROOT_CODE).
esp_err_t ble_link_start(const char *label_code, bool root_code);
