#pragma once

// The receiver's configuration and its validation rules (docs/provisioning.md, CONFIG TLVs).
// Pure C, shared by the configuration store and the setup messages, and tested on the host
// (tests/test_uplink.py, tests/test_provisioning.py).

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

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

// One bit per field, for the calls that change only some of them.
enum {
    CONFIG_FIELD_SSID = 1u << 0,
    CONFIG_FIELD_PASSWORD = 1u << 1,
    CONFIG_FIELD_URL = 1u << 2,
    CONFIG_FIELD_TOKEN = 1u << 3,
    CONFIG_FIELD_ROOM_ID = 1u << 4,
    CONFIG_FIELD_ROOM_NAME = 1u << 5,
    CONFIG_FIELD_HEARTBEAT = 1u << 6,
};

bool config_valid_ssid(const char *ssid);              // 1-32 bytes.
bool config_valid_password(const char *password);      // 8-64 bytes (WPA2/WPA3-Personal).
// https://host[:port][/base] without a trailing '/'; http:// only when allow_http.
bool config_valid_backend_url(const char *url, bool allow_http);
bool config_valid_token(const char *token);            // 16-128 printable ASCII, no space or '"'.
bool config_valid_room_id(const char *room_id);        // 1-36 of [A-Za-z0-9._-].
bool config_valid_room_name(const char *room_name);    // 1-48 bytes, no control characters.
bool config_valid_heartbeat(uint16_t seconds);         // 60-3600 s.
// Boot counter of this boot, 1 to 2^31 - 1. It is part of every event ID, so with nothing
// stored (first boot or erased NVS) it starts at `random`: from 1 again, old IDs would be
// repeated and the backend would take new falls for duplicates.
uint32_t config_next_boot_count(bool stored, uint32_t previous, uint32_t random);
