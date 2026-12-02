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

// Read the device identifier and increment the boot counter. Call once, after nvs_flash_init.
esp_err_t config_store_init(void);

const char *config_store_device_id(void);     // "wisentry-" + 12 lowercase hex digits.
uint32_t config_store_boot_count(void);       // This boot's number (1 on the first boot).

// Load the configuration, field by field from NVS or else from the Kconfig fallbacks.
esp_err_t config_store_load(device_config_t *config);

// Store the given CONFIG_FIELD_* fields of `config` (setup); the others keep their stored
// value or their Kconfig fallback. Erase removes every field (factory reset).
esp_err_t config_store_save(const device_config_t *config, uint32_t fields);
esp_err_t config_store_erase(void);

// True in laboratory builds (CONFIG_WISENTRY_ALLOW_HTTP), which accept http:// backends.
bool config_store_allows_http(void);
