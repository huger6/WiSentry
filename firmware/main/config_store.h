#pragma once

// The receiver's configuration in NVS (namespace "wisentry"), written by provisioning
// (docs/provisioning.md). Until a receiver is provisioned, each missing field falls back to
// a development value from Kconfig: the Wi-Fi SSID and password of "CSI capture
// configuration", and the backend settings of "WiSentry backend". Also owns the device
// identifier and the boot counter used in event IDs (docs/backend_api.md).

#include <stdbool.h>
#include <stdint.h>
#include "esp_err.h"
#include "config_rules.h"

#define CONFIG_STORE_NAMESPACE "wisentry"     // Also holds the model store's flag.

typedef struct {
    char wifi_ssid[CONFIG_SSID_MAX + 1];       // Network to join.
    char wifi_password[CONFIG_PASSWORD_MAX + 1]; // Its WPA2/WPA3-Personal password.
    char backend_url[CONFIG_URL_MAX + 1];      // Base URL, no trailing '/'.
    char device_token[CONFIG_TOKEN_MAX + 1];   // Bearer token issued by the backend.
    char room_id[CONFIG_ROOM_ID_MAX + 1];      // Room identifier.
    char room_name[CONFIG_ROOM_NAME_MAX + 1];  // Room name shown by the app.
    uint16_t heartbeat_interval_s;             // Seconds between heartbeats.
    bool provisioned;                          // The Wi-Fi settings came from NVS.
    bool backend_valid;                        // backend_url and device_token pass validation.
} device_config_t;

// Read the device identifier and increment the boot counter. Call once, after nvs_flash_init.
esp_err_t config_store_init(void);

const char *config_store_device_id(void);     // "wisentry-" + 12 lowercase hex digits.
uint32_t config_store_boot_count(void);       // This boot's number (1 on the first boot).

// Load the configuration, field by field from NVS or else from the Kconfig fallbacks.
esp_err_t config_store_load(device_config_t *config);

// Store a complete configuration (provisioning) and erase it (factory reset).
esp_err_t config_store_save(const device_config_t *config);
esp_err_t config_store_erase(void);
