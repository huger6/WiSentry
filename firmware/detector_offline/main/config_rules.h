#pragma once

// Validation rules of the provisioned configuration (docs/provisioning.md, CONFIG TLVs).
// Pure C, shared by the configuration store and the provisioning parser, and tested on
// the host (tests/test_uplink.py).

#include <stdbool.h>
#include <stddef.h>

#define CONFIG_SSID_MAX 32
#define CONFIG_PASSWORD_MIN 8
#define CONFIG_PASSWORD_MAX 64
#define CONFIG_URL_MAX 128
#define CONFIG_TOKEN_MIN 16
#define CONFIG_TOKEN_MAX 128
#define CONFIG_ROOM_ID_MAX 36
#define CONFIG_ROOM_NAME_MAX 48
#define CONFIG_HEARTBEAT_MIN_S 60
#define CONFIG_HEARTBEAT_MAX_S 3600

bool config_valid_ssid(const char *ssid);              // 1-32 bytes.
bool config_valid_password(const char *password);      // 8-64 bytes (WPA2/WPA3-Personal).
// https://host[:port][/base] without a trailing '/'; http:// only when allow_http.
bool config_valid_backend_url(const char *url, bool allow_http);
bool config_valid_token(const char *token);            // 16-128 printable ASCII, no space or '"'.
bool config_valid_room_id(const char *room_id);        // 1-36 of [A-Za-z0-9._-].
bool config_valid_room_name(const char *room_name);    // 1-48 bytes, no control characters.
