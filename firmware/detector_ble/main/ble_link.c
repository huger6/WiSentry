#include "ble_link.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "esp_check.h"
#include "esp_log.h"
#include "esp_mac.h"
#include "protocomm.h"
#include "protocomm_ble.h"
#include "protocomm_security1.h"
#include "setup_service.h"

// Endpoint names and 16-bit IDs that the app looks for (Espressif's usual numbering).
#define ENDPOINT_SESSION "prov-session"
#define ENDPOINT_VERSION "proto-ver"
#define ENDPOINT_DATA "custom-data"

static const char *TAG = "ble_link";          // ESP-IDF log tag for this module.
static protocomm_t *s_protocomm;              // Transport, session and endpoints.
static protocomm_security1_params_t s_label;  // Read by protocomm for every new session.
static protocomm_security_t s_security;       // Security 1, with the choice of code in on_session.
static bool s_root_code;                      // The test code is accepted too.

// A message of the key exchange. Security 1 mixes the code into the key in its first message,
// so the phone has to say then that it uses the test code.
static esp_err_t on_session(protocomm_security_handle_t handle, const void *label, uint32_t session_id,
                            const uint8_t *message, ssize_t length, uint8_t **response, ssize_t *response_length,
                            void *context)
{
    static const protocomm_security1_params_t root = {
        .data = (const uint8_t *)PROV_ROOT_CODE,
        .len = sizeof(PROV_ROOT_CODE) - 1,
    };
    const void *code = label;                 // The code this session must prove.
    if (s_root_code && message != NULL && length > 0 && prov_has_root_hint(message, (size_t)length)) {
        ESP_LOGW(TAG, "the phone uses the test code");
        code = &root;
        length -= (ssize_t)PROV_ROOT_HINT_SIZE;
    }
    return protocomm_security1.security_req_handler(handle, code, session_id, message, length, response,
                                                    response_length, context);
}

// A decrypted request of an authenticated phone. Runs in the NimBLE host task.
static esp_err_t on_request(uint32_t session_id, const uint8_t *request, ssize_t length, uint8_t **response,
                            ssize_t *response_length, void *context)
{
    (void)session_id;
    (void)context;
    uint8_t *buffer = malloc(PROV_MAX_RESPONSE); // Freed by protocomm.
    if (buffer == NULL)
        return ESP_ERR_NO_MEM;
    size_t size = setup_service_handle(PROV_TRANSPORT_BLE, request, length > 0 ? (size_t)length : 0, buffer,
                                       PROV_MAX_RESPONSE);
    *response = buffer;
    *response_length = (ssize_t)size;
    return ESP_OK;
}

esp_err_t ble_link_start(const char *label_code, bool root_code)
{
    static protocomm_ble_name_uuid_t endpoints[] = {
        { ENDPOINT_SESSION, 0xFF51 },
        { ENDPOINT_VERSION, 0xFF53 },
        { ENDPOINT_DATA, 0xFF54 },
    };
    protocomm_ble_config_t config = {
        // 021a9004-0382-4aea-bff4-6b3f1c5adfb4, least significant byte first.
        .service_uuid = { 0xb4, 0xdf, 0x5a, 0x1c, 0x3f, 0x6b, 0xf4, 0xbf,
                          0xea, 0x4a, 0x82, 0x03, 0x04, 0x90, 0x1a, 0x02 },
        .nu_lookup_count = sizeof(endpoints) / sizeof(endpoints[0]),
        .nu_lookup = endpoints,
    };
    uint8_t mac[6];                           // Factory base MAC.
    ESP_RETURN_ON_ERROR(esp_read_mac(mac, ESP_MAC_BASE), TAG, "MAC read failed");
    snprintf(config.device_name, sizeof(config.device_name), "WiSentry-%02X%02X%02X", mac[3], mac[4], mac[5]);

    s_label.data = (const uint8_t *)label_code;
    s_label.len = (uint16_t)strlen(label_code);
    if (s_label.len == 0)
        return ESP_ERR_INVALID_STATE;         // Without its code, anyone nearby could connect.
    s_root_code = root_code;
    s_security = protocomm_security1;
    s_security.security_req_handler = on_session;
    s_protocomm = protocomm_new();
    if (s_protocomm == NULL)
        return ESP_ERR_NO_MEM;
    ESP_RETURN_ON_ERROR(protocomm_ble_start(s_protocomm, &config), TAG, "BLE start failed");
    ESP_RETURN_ON_ERROR(protocomm_set_version(s_protocomm, ENDPOINT_VERSION,
                                              "{\"prov\":{\"ver\":\"v1.1\",\"sec_ver\":1,\"cap\":[]},"
                                              "\"wisentry\":{\"ver\":2}}"),
                        TAG, "version endpoint failed");
    ESP_RETURN_ON_ERROR(protocomm_set_security(s_protocomm, ENDPOINT_SESSION, &s_security, &s_label), TAG,
                        "session endpoint failed");
    ESP_RETURN_ON_ERROR(protocomm_add_endpoint(s_protocomm, ENDPOINT_DATA, on_request, NULL), TAG,
                        "data endpoint failed");
    ESP_LOGW(TAG, "advertising as %s", config.device_name);
    if (root_code)
        ESP_LOGW(TAG, "TEST BUILD: the code '%s' is accepted from any phone nearby", PROV_ROOT_CODE);
    return ESP_OK;
}
