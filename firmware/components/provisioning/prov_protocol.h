#pragma once

// Setup messages (docs/provisioning.md): the requests a phone or a PC sends over BLE or USB
// to configure the receiver and to install a model or a firmware. The numbers come from
// provisioning_spec.json, and tests/test_provisioning.py checks that they agree.
//
// Pure C, no ESP-IDF headers. This file decides what a request means and whether it is
// allowed. Everything that touches the hardware (NVS, flash, Wi-Fi) is a hook.

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include "config_rules.h"

#define PROV_PROTOCOL_VERSION 2
#define PROV_MAX_REQUEST_BLE 512               // Largest BLE characteristic value.
#define PROV_MAX_REQUEST_USB 1024              // Largest USB frame payload.
#define PROV_MAX_RESPONSE 512
#define PROV_CHUNK_OVERHEAD 6                  // UPLOAD_CHUNK bytes before the data.
#define PROV_LABEL_CODE_LENGTH 24              // Lowercase hexadecimal characters.
#define PROV_SHA256_SIZE 32

// Test code, accepted over BLE only in builds with CONFIG_WISENTRY_SETUP_ROOT_CODE. The phone
// adds the hint to the end of its session messages to say that it uses this code: an unknown
// protobuf field, which a build without the option ignores.
#define PROV_ROOT_CODE "root"
#define PROV_ROOT_HINT "\x7a\x04root"
#define PROV_ROOT_HINT_SIZE (sizeof(PROV_ROOT_HINT) - 1)

typedef enum {
    PROV_OP_GET_INFO = 1,
    PROV_OP_GET_STATUS = 2,
    PROV_OP_SET_CONFIG = 3,
    PROV_OP_COMMIT_CONFIG = 4,
    PROV_OP_UPLOAD_BEGIN = 5,
    PROV_OP_UPLOAD_CHUNK = 6,
    PROV_OP_UPLOAD_COMMIT = 7,
    PROV_OP_UPLOAD_ABORT = 8,
    PROV_OP_USE_DEFAULT_MODEL = 9,
    PROV_OP_FINISH = 10,
    PROV_OP_FACTORY_RESET = 11,
    PROV_OP_ENTER_SETUP = 12,
    PROV_OP_GET_LABEL = 13,
} prov_op_t;

typedef enum {
    PROV_STATUS_OK = 0,
    PROV_STATUS_UNKNOWN_OP = 1,
    PROV_STATUS_BAD_REQUEST = 2,
    PROV_STATUS_INVALID_FIELD = 3,             // Payload: u8 field type.
    PROV_STATUS_BUSY = 4,
    PROV_STATUS_NOT_ALLOWED = 5,
    PROV_STATUS_STORAGE_ERROR = 6,
    PROV_STATUS_BAD_OFFSET = 7,                // Payload: u32 expected offset.
    PROV_STATUS_BAD_HASH = 8,
    PROV_STATUS_BAD_PACKAGE = 9,
    PROV_STATUS_INCOMPATIBLE = 10,
    PROV_STATUS_TOO_LARGE = 11,
    PROV_STATUS_SETUP_REQUIRED = 12,
} prov_status_t;

typedef enum {
    PROV_CONFIG_WIFI_SSID = 1,
    PROV_CONFIG_WIFI_PASSWORD = 2,
    PROV_CONFIG_BACKEND_URL = 3,
    PROV_CONFIG_DEVICE_TOKEN = 4,
    PROV_CONFIG_ROOM_ID = 5,
    PROV_CONFIG_ROOM_NAME = 6,
    PROV_CONFIG_HEARTBEAT_INTERVAL = 7,
} prov_config_field_t;

typedef enum {
    PROV_INFO_PROTOCOL_VERSION = 1,
    PROV_INFO_DEVICE_ID = 2,
    PROV_INFO_FIRMWARE_VERSION = 3,
    PROV_INFO_CONFIGURED = 4,
    PROV_INFO_MODEL_ID = 5,
    PROV_INFO_MODEL_SOURCE = 6,
    PROV_INFO_MODEL_HASH = 7,
    PROV_INFO_MAX_MESSAGE = 8,
    PROV_INFO_MAX_MODEL_SIZE = 9,
    PROV_INFO_ROOM_ID = 10,
    PROV_INFO_WIFI_SSID = 11,
    PROV_INFO_BACKEND_URL = 12,
    PROV_INFO_PROJECT_NAME = 13,
    PROV_INFO_MAX_FIRMWARE_SIZE = 14,
    PROV_INFO_SETUP_MODE = 15,
    PROV_INFO_ROOM_NAME = 16,
} prov_info_field_t;

typedef enum {
    PROV_FIELD_STATE = 1,
    PROV_FIELD_WIFI_ERROR = 2,
    PROV_FIELD_IPV4 = 3,
    PROV_FIELD_RSSI = 4,
    PROV_FIELD_WIFI_CHANNEL = 5,
    PROV_FIELD_BACKEND_HTTP_STATUS = 6,
    PROV_FIELD_BACKEND_ERROR = 7,
    PROV_FIELD_UPLOAD_KIND = 8,
    PROV_FIELD_UPLOAD_OFFSET = 9,
    PROV_FIELD_UPLOAD_SIZE = 10,
} prov_status_field_t;

typedef enum {
    PROV_STATE_UNCONFIGURED = 0,               // No stored configuration.
    PROV_STATE_CONFIGURED = 1,                 // Configuration stored, nothing in progress.
    PROV_STATE_WIFI_CONNECTING = 2,
    PROV_STATE_WIFI_FAILED = 3,                // Nothing was saved; see wifi_error.
    PROV_STATE_WIFI_CONNECTED = 4,             // Has an IP address; saving.
    PROV_STATE_BACKEND_CHECKING = 5,           // Saved; sending the check heartbeat.
    PROV_STATE_BACKEND_FAILED = 6,             // Saved; see backend_error.
    PROV_STATE_ONLINE = 7,                     // Saved; Wi-Fi and backend both work.
    PROV_STATE_DETECTING = 8,                  // Normal operation, outside setup.
    PROV_STATE_SAVE_FAILED = 9,                // Wi-Fi worked, NVS did not.
    PROV_STATE_LOCAL_ONLY = 10,                // Saved; Wi-Fi works, no backend configured.
} prov_state_t;

typedef enum {
    PROV_WIFI_ERROR_NONE = 0,
    PROV_WIFI_ERROR_NOT_FOUND = 1,
    PROV_WIFI_ERROR_AUTH_FAILED = 2,
    PROV_WIFI_ERROR_ASSOC_FAILED = 3,
    PROV_WIFI_ERROR_DHCP_TIMEOUT = 4,
    PROV_WIFI_ERROR_DISCONNECTED = 5,
} prov_wifi_error_t;

typedef enum {
    PROV_BACKEND_ERROR_NONE = 0,
    PROV_BACKEND_ERROR_DNS = 1,
    PROV_BACKEND_ERROR_CONNECT = 2,
    PROV_BACKEND_ERROR_TLS = 3,
    PROV_BACKEND_ERROR_TIMEOUT = 4,
    PROV_BACKEND_ERROR_HTTP_STATUS = 5,
    PROV_BACKEND_ERROR_OTHER = 6,
} prov_backend_error_t;

typedef enum {
    PROV_UPLOAD_NONE = 0,
    PROV_UPLOAD_MODEL = 1,
    PROV_UPLOAD_FIRMWARE = 2,
} prov_upload_kind_t;

typedef enum {
    PROV_MODEL_NONE = 0,
    PROV_MODEL_BUILT_IN = 1,
    PROV_MODEL_UPLOADED = 2,
} prov_model_source_t;

#define PROV_COMMIT_SKIP_TEST 1u               // COMMIT_CONFIG flag: save without a Wi-Fi test.

typedef enum {
    PROV_TRANSPORT_BLE = 0,                    // Authenticated with the label code.
    PROV_TRANSPORT_USB = 1,                    // Physical access is the credential.
} prov_transport_t;

// What the receiver must do once the response was sent.
typedef enum {
    PROV_ACTION_NONE = 0,
    PROV_ACTION_RESTART = 1,                   // Leave setup and start detecting.
    PROV_ACTION_RESTART_TO_SETUP = 2,          // Restart into setup.
} prov_action_t;

typedef struct {
    const char *device_id;                     // "wisentry-" + 12 hex digits.
    const char *firmware_version;
    const char *project_name;                  // CMake project of the running firmware.
    const char *model_id;                      // "" without a model.
    uint8_t model_source;                      // prov_model_source_t.
    uint8_t model_hash[8];                     // Start of the model package's SHA-256.
    uint32_t max_model_size;                   // Bytes of the `model` partition.
    uint32_t max_firmware_size;                // Bytes of one application slot.
} prov_info_t;

typedef struct {
    uint8_t state;                             // prov_state_t.
    uint8_t wifi_error;                        // prov_wifi_error_t.
    bool connected;                            // The next three fields are valid.
    uint8_t ipv4[4];                           // Network order.
    int8_t rssi;                               // dBm.
    uint8_t wifi_channel;
    uint16_t backend_http_status;              // 0 without a response.
    uint8_t backend_error;                     // prov_backend_error_t.
} prov_link_status_t;

// Everything that depends on the hardware. All hooks run in the caller's task.
typedef struct {
    void (*get_info)(void *context, prov_info_t *info);
    void (*get_status)(void *context, prov_link_status_t *status);
    // The configuration in use (stored values, or the development fallbacks).
    void (*get_config)(void *context, device_config_t *config);
    // Start testing and saving `config`, whose `fields` were changed. Returns at once; the
    // progress shows in get_status. BUSY while another commit runs.
    prov_status_t (*commit)(void *context, const device_config_t *config, uint32_t fields, bool skip_test);
    prov_status_t (*upload_begin)(void *context, prov_upload_kind_t kind, uint32_t size);
    prov_status_t (*upload_write)(void *context, uint32_t offset, const uint8_t *data, size_t length);
    // Check the whole upload and make it the active one. `id` receives the model ID or the
    // firmware version (at most id_size - 1 characters).
    prov_status_t (*upload_finish)(void *context, const uint8_t sha256[PROV_SHA256_SIZE], char *id, size_t id_size);
    void (*upload_abort)(void *context);
    prov_status_t (*use_default_model)(void *context);
    prov_status_t (*factory_reset)(void *context);
    bool (*get_label)(void *context, char label[PROV_LABEL_CODE_LENGTH + 1]);
} prov_hooks_t;

typedef struct {
    prov_upload_kind_t kind;                   // PROV_UPLOAD_NONE when no upload is open.
    uint32_t size;                             // Announced bytes.
    uint32_t next;                             // Offset of the next chunk.
    uint32_t last_offset;                      // Offset of the last accepted chunk.
    uint8_t sha256[PROV_SHA256_SIZE];          // Announced hash.
} prov_upload_t;

typedef struct {
    const prov_hooks_t *hooks;
    void *context;                             // Passed to every hook.
    bool setup_mode;                           // Setup is open; otherwise only a few requests work.
    bool allow_http;                           // Laboratory builds accept http:// backends.
    bool label_over_ble;                       // The test code is accepted: BLE may read the label code.
    device_config_t pending;                   // Fields received with SET_CONFIG.
    uint32_t pending_fields;                   // CONFIG_FIELD_* bits present in `pending`.
    prov_upload_t upload;
    prov_action_t action;                      // Requested by the last handled message.
} prov_session_t;

void prov_session_init(prov_session_t *session, const prov_hooks_t *hooks, void *context, bool setup_mode,
                       bool allow_http);

// Whether a session message says that the phone uses the test code.
bool prov_has_root_hint(const uint8_t *message, size_t length);

// Handle one request and write its response (at least PROV_MAX_RESPONSE bytes of room).
// Returns the response length; every request gets one. Not reentrant: serialize the callers.
size_t prov_handle(prov_session_t *session, prov_transport_t transport, const uint8_t *request, size_t length,
                   uint8_t *response, size_t capacity);

// The action requested by the last message; reading it clears it.
prov_action_t prov_take_action(prov_session_t *session);
