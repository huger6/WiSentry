#include "config_store.h"

#include <stdio.h>
#include <string.h>
#include "esp_log.h"
#include "esp_mac.h"
#include "esp_random.h"
#include "nvs.h"
#include "sdkconfig.h"

#define KEY_SSID "wifi_ssid"                  // NVS keys (at most 15 characters).
#define KEY_PASSWORD "wifi_pass"
#define KEY_URL "backend_url"
#define KEY_TOKEN "dev_token"
#define KEY_ROOM_ID "room_id"
#define KEY_ROOM_NAME "room_name"
#define KEY_HEARTBEAT "hb_interval"
#define KEY_BOOT "boot_count"

#if CONFIG_WISENTRY_ALLOW_HTTP
#define ALLOW_HTTP true                       // Laboratory builds accept http:// (mock backend).
#else
#define ALLOW_HTTP false
#endif

static const char *TAG = "config_store";      // ESP-IDF log tag for this module.
static char s_device_id[24];                  // "wisentry-" + 12 hex digits.
static uint32_t s_boot_count;                 // This boot's number.

esp_err_t config_store_init(void)
{
    uint8_t mac[6];                           // Factory base MAC.
    esp_err_t err = esp_read_mac(mac, ESP_MAC_BASE);
    if (err != ESP_OK)
        return err;
    snprintf(s_device_id, sizeof(s_device_id), "wisentry-%02x%02x%02x%02x%02x%02x",
             mac[0], mac[1], mac[2], mac[3], mac[4], mac[5]);

    nvs_handle_t handle;                      // Read-write handle for the counter.
    err = nvs_open(CONFIG_STORE_NAMESPACE, NVS_READWRITE, &handle);
    if (err != ESP_OK)
        return err;
    uint32_t previous = 0;                    // Counter of the previous boot.
    bool stored = nvs_get_u32(handle, KEY_BOOT, &previous) == ESP_OK; // False after an NVS erase.
    s_boot_count = config_next_boot_count(stored, previous, esp_random());
    err = nvs_set_u32(handle, KEY_BOOT, s_boot_count);
    if (err == ESP_OK)
        err = nvs_commit(handle);
    nvs_close(handle);
    return err;
}

const char *config_store_device_id(void) { return s_device_id; }
uint32_t config_store_boot_count(void) { return s_boot_count; }
bool config_store_allows_http(void) { return ALLOW_HTTP; }

// Copy an NVS string into `target`, or the fallback when the key is absent or too long.
static bool read_string(nvs_handle_t handle, bool opened, const char *key, char *target, size_t size,
                        const char *fallback)
{
    size_t length = size;                     // In: buffer size; out: bytes written with the NUL.
    if (opened && nvs_get_str(handle, key, target, &length) == ESP_OK)
        return true;
    snprintf(target, size, "%s", fallback);
    return false;
}

esp_err_t config_store_load(device_config_t *config)
{
    memset(config, 0, sizeof(*config));
    nvs_handle_t handle = 0;                  // Read-only handle (unused when the namespace is absent).
    bool opened = nvs_open(CONFIG_STORE_NAMESPACE, NVS_READONLY, &handle) == ESP_OK;
    config->provisioned = read_string(handle, opened, KEY_SSID, config->wifi_ssid, sizeof(config->wifi_ssid),
                                      CONFIG_WIFI_SSID);
    read_string(handle, opened, KEY_PASSWORD, config->wifi_password, sizeof(config->wifi_password),
                CONFIG_WIFI_PASSWORD);
    read_string(handle, opened, KEY_URL, config->backend_url, sizeof(config->backend_url),
                CONFIG_WISENTRY_DEV_BACKEND_URL);
    read_string(handle, opened, KEY_TOKEN, config->device_token, sizeof(config->device_token),
                CONFIG_WISENTRY_DEV_DEVICE_TOKEN);
    read_string(handle, opened, KEY_ROOM_ID, config->room_id, sizeof(config->room_id), CONFIG_WISENTRY_DEV_ROOM_ID);
    read_string(handle, opened, KEY_ROOM_NAME, config->room_name, sizeof(config->room_name),
                CONFIG_WISENTRY_DEV_ROOM_NAME);
    config->heartbeat_interval_s = CONFIG_WISENTRY_HEARTBEAT_INTERVAL_S;
    if (opened) {
        uint16_t interval = 0;                // Provisioned interval, if any.
        if (nvs_get_u16(handle, KEY_HEARTBEAT, &interval) == ESP_OK && config_valid_heartbeat(interval))
            config->heartbeat_interval_s = interval;
        nvs_close(handle);
    }

    if (!config_valid_room_id(config->room_id))
        snprintf(config->room_id, sizeof(config->room_id), "%s", "unknown");
    if (!config_valid_room_name(config->room_name))
        snprintf(config->room_name, sizeof(config->room_name), "%s", config->room_id);
    config->backend_valid = config_valid_backend_url(config->backend_url, ALLOW_HTTP) &&
                            config_valid_token(config->device_token);
    if (config->backend_url[0] && !config->backend_valid)
        ESP_LOGW(TAG, "backend URL or token invalid%s: alerts stay local",
                 ALLOW_HTTP ? "" : " (http:// needs CONFIG_WISENTRY_ALLOW_HTTP)");
    return ESP_OK;
}

esp_err_t config_store_save(const device_config_t *config, uint32_t fields)
{
    nvs_handle_t handle;                      // Read-write handle.
    esp_err_t err = nvs_open(CONFIG_STORE_NAMESPACE, NVS_READWRITE, &handle);
    if (err != ESP_OK)
        return err;
    const struct { uint32_t bit; const char *key; const char *value; } strings[] = {
        { CONFIG_FIELD_SSID, KEY_SSID, config->wifi_ssid },
        { CONFIG_FIELD_PASSWORD, KEY_PASSWORD, config->wifi_password },
        { CONFIG_FIELD_URL, KEY_URL, config->backend_url },
        { CONFIG_FIELD_TOKEN, KEY_TOKEN, config->device_token },
        { CONFIG_FIELD_ROOM_ID, KEY_ROOM_ID, config->room_id },
        { CONFIG_FIELD_ROOM_NAME, KEY_ROOM_NAME, config->room_name },
    };
    for (size_t i = 0; err == ESP_OK && i < sizeof(strings) / sizeof(strings[0]); ++i)
        if (fields & strings[i].bit)
            err = nvs_set_str(handle, strings[i].key, strings[i].value);
    if (err == ESP_OK && (fields & CONFIG_FIELD_HEARTBEAT))
        err = nvs_set_u16(handle, KEY_HEARTBEAT, config->heartbeat_interval_s);
    if (err == ESP_OK)
        err = nvs_commit(handle);
    nvs_close(handle);
    return err;
}

esp_err_t config_store_erase(void)
{
    nvs_handle_t handle;                      // Read-write handle.
    esp_err_t err = nvs_open(CONFIG_STORE_NAMESPACE, NVS_READWRITE, &handle);
    if (err != ESP_OK)
        return err;
    static const char *const keys[] = { KEY_SSID, KEY_PASSWORD, KEY_URL, KEY_TOKEN, KEY_ROOM_ID, KEY_ROOM_NAME,
                                        KEY_HEARTBEAT };
    for (size_t i = 0; i < sizeof(keys) / sizeof(keys[0]); ++i) {
        esp_err_t erased = nvs_erase_key(handle, keys[i]);
        if (erased != ESP_OK && erased != ESP_ERR_NVS_NOT_FOUND)
            err = erased;
    }
    esp_err_t committed = nvs_commit(handle);
    nvs_close(handle);
    return err != ESP_OK ? err : committed;
}
