// Host stand-in for the receiver's hardware, so tests/test_provisioning.py can drive
// firmware/components/provisioning/prov_protocol.c. One session and one fake device.

#include <string.h>
#include "button_gesture.h"
#include "prov_protocol.h"

#define UPLOAD_CAPACITY 4096u

typedef struct {
    device_config_t config;                    // Stored configuration.
    uint8_t flash[UPLOAD_CAPACITY];            // Uploaded bytes.
    uint32_t written;                          // Bytes accepted by upload_write.
    uint32_t begins, aborts, finishes, commits, resets, defaults; // Hook call counters.
    uint32_t last_fields;                      // Fields of the last commit.
    bool last_skip_test;
    prov_link_status_t status;                 // Returned by get_status.
    prov_status_t commit_result, begin_result, write_result, finish_result;
} fake_device_t;

static fake_device_t s_device;
static prov_session_t s_session;

static void get_info(void *context, prov_info_t *info)
{
    (void)context;
    info->device_id = "wisentry-a0b1c2d3e4f5";
    info->firmware_version = "v1.2.3-4-gabcdef0-dirty";
    info->project_name = "wisentry_detector_ble";
    info->model_id = "20261122_191737_cnn_gru_capture_6957fa";
    info->model_source = PROV_MODEL_BUILT_IN;
    memcpy(info->model_hash, "\x01\x02\x03\x04\x05\x06\x07\x08", 8);
    info->max_model_size = 2048;
    info->max_firmware_size = UPLOAD_CAPACITY;
}

static void get_status(void *context, prov_link_status_t *status) { (void)context; *status = s_device.status; }
static void get_config(void *context, device_config_t *config) { (void)context; *config = s_device.config; }

static prov_status_t commit(void *context, const device_config_t *config, uint32_t fields, bool skip_test)
{
    (void)context;
    ++s_device.commits;
    s_device.last_fields = fields;
    s_device.last_skip_test = skip_test;
    if (s_device.commit_result == PROV_STATUS_OK) {
        s_device.config = *config;
        s_device.config.provisioned = true;
    }
    return s_device.commit_result;
}

static prov_status_t upload_begin(void *context, prov_upload_kind_t kind, uint32_t size)
{
    (void)context; (void)kind; (void)size;
    ++s_device.begins;
    s_device.written = 0;
    return s_device.begin_result;
}

static prov_status_t upload_write(void *context, uint32_t offset, const uint8_t *data, size_t length)
{
    (void)context;
    if (s_device.write_result != PROV_STATUS_OK)
        return s_device.write_result;
    if (offset + length > UPLOAD_CAPACITY)
        return PROV_STATUS_STORAGE_ERROR;
    memcpy(s_device.flash + offset, data, length);
    s_device.written += (uint32_t)length;
    return PROV_STATUS_OK;
}

static prov_status_t upload_finish(void *context, const uint8_t sha256[PROV_SHA256_SIZE], char *id, size_t id_size)
{
    (void)context; (void)sha256;
    ++s_device.finishes;
    strncpy(id, "room_v2", id_size - 1);
    return s_device.finish_result;
}

static void upload_abort(void *context) { (void)context; ++s_device.aborts; }
static prov_status_t use_default(void *context) { (void)context; ++s_device.defaults; return PROV_STATUS_OK; }
static prov_status_t factory_reset(void *context)
{
    (void)context;
    ++s_device.resets;
    memset(&s_device.config, 0, sizeof(s_device.config));
    return PROV_STATUS_OK;
}

static bool get_label(void *context, char label[PROV_LABEL_CODE_LENGTH + 1])
{
    (void)context;
    memcpy(label, "0123456789abcdef01234567", PROV_LABEL_CODE_LENGTH + 1);
    return true;
}

static const prov_hooks_t HOOKS = { get_info, get_status, get_config, commit, upload_begin, upload_write,
                                    upload_finish, upload_abort, use_default, factory_reset, get_label };

void harness_reset(int setup_mode, int allow_http, int provisioned)
{
    memset(&s_device, 0, sizeof(s_device));
    s_device.config.heartbeat_interval_s = 300;
    strcpy(s_device.config.room_id, "unknown");
    strcpy(s_device.config.room_name, "unknown");
    if (provisioned) {
        strcpy(s_device.config.wifi_ssid, "OldNet");
        strcpy(s_device.config.wifi_password, "old-password");
        strcpy(s_device.config.room_id, "old-room");
        strcpy(s_device.config.room_name, "Old room");
        s_device.config.provisioned = true;
    }
    prov_session_init(&s_session, &HOOKS, NULL, setup_mode != 0, allow_http != 0);
}

size_t harness_handle(int transport, const uint8_t *request, size_t length, uint8_t *response, size_t capacity)
{
    return prov_handle(&s_session, (prov_transport_t)transport, request, length, response, capacity);
}

void harness_allow_label_over_ble(void) { s_session.label_over_ble = true; }
int harness_root_hint(const uint8_t *message, size_t length) { return prov_has_root_hint(message, length); }
int harness_take_action(void) { return (int)prov_take_action(&s_session); }
void harness_set_state(int state) { s_device.status.state = (uint8_t)state; }

void harness_set_connected(void)
{
    static const uint8_t address[4] = { 192, 168, 4, 2 };
    s_device.status.connected = true;
    memcpy(s_device.status.ipv4, address, 4);
    s_device.status.rssi = -48;
    s_device.status.wifi_channel = 36;
}

void harness_set_results(int commit_result, int begin_result, int write_result, int finish_result)
{
    s_device.commit_result = (prov_status_t)commit_result;
    s_device.begin_result = (prov_status_t)begin_result;
    s_device.write_result = (prov_status_t)write_result;
    s_device.finish_result = (prov_status_t)finish_result;
}

uint32_t harness_counter(int which)
{
    const uint32_t counters[] = { s_device.begins, s_device.aborts, s_device.finishes, s_device.commits,
                                  s_device.resets, s_device.defaults, s_device.written, s_device.last_fields,
                                  s_device.last_skip_test };
    return counters[which];
}

const uint8_t *harness_flash(void) { return s_device.flash; }
const char *harness_config(int which)
{
    switch (which) {
    case 1: return s_device.config.wifi_ssid;
    case 2: return s_device.config.wifi_password;
    case 3: return s_device.config.backend_url;
    case 4: return s_device.config.device_token;
    case 5: return s_device.config.room_id;
    default: return s_device.config.room_name;
    }
}

int harness_pending_password_cleared(void) { return s_session.pending.wifi_password[0] == '\0'; }

static button_gesture_t s_button;
void harness_button_reset(void) { memset(&s_button, 0, sizeof(s_button)); }
int harness_button(int sample, uint32_t now_ms) { return (int)button_gesture_update(&s_button, sample != 0, now_ms); }
int harness_button_preview(uint32_t now_ms) { return (int)button_gesture_preview(&s_button, now_ms); }
