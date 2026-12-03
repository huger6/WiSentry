#include "setup_service.h"

#include <stdio.h>
#include <string.h>
#include "freertos/FreeRTOS.h"
#include "freertos/semphr.h"
#include "freertos/task.h"
#include "esp_app_desc.h"
#include "esp_log.h"
#include "esp_netif.h"
#include "esp_timer.h"
#include "psa/crypto.h"
#include "sdkconfig.h"
#include "config_store.h"
#include "firmware_update.h"
#include "inference_task.h"
#include "label_code.h"
#include "model_store.h"
#include "model_upload.h"
#include "restart.h"
#include "setup_wifi.h"
#include "uplink.h"
#include "wifi_connection.h"
#include "wsm_format.h"

#define RESTART_DELAY_MS 1500u                // Time for the phone to read the last response.
#define WORKER_STACK 8192                     // The backend check runs a TLS handshake.
#define PROBE_QUIET_MS 30000u                 // No background Wi-Fi tries this soon after a request.

// The uplink's reasons and the setup protocol's must be the same numbers.
_Static_assert((int)UPLINK_CHECK_DNS == (int)PROV_BACKEND_ERROR_DNS &&
               (int)UPLINK_CHECK_CONNECT == (int)PROV_BACKEND_ERROR_CONNECT &&
               (int)UPLINK_CHECK_TLS == (int)PROV_BACKEND_ERROR_TLS &&
               (int)UPLINK_CHECK_TIMEOUT == (int)PROV_BACKEND_ERROR_TIMEOUT &&
               (int)UPLINK_CHECK_HTTP_STATUS == (int)PROV_BACKEND_ERROR_HTTP_STATUS &&
               (int)UPLINK_CHECK_OTHER == (int)PROV_BACKEND_ERROR_OTHER,
               "uplink_check_t must match prov_backend_error_t");

typedef enum {
    JOB_COMMIT = 0,                           // Test and save a configuration.
    JOB_PROBE = 1,                            // Try the stored network.
} job_kind_t;

static const char *TAG = "setup_service";     // ESP-IDF log tag for this module.
static prov_session_t s_session;              // Request handling (guarded by s_lock).
static SemaphoreHandle_t s_lock;              // Serializes BLE and USB.
static bool s_setup_mode;                     // Setup is open.
static volatile uint32_t s_last_request_ms;   // Time of the last request.
static TaskHandle_t s_worker;                 // Runs the jobs; setup only.
static volatile bool s_busy;                  // A job is running.
static job_kind_t s_job;                      // That job.
static device_config_t s_job_config;          // Configuration being tested.
static uint32_t s_job_fields;                 // Its changed fields.
static bool s_job_skip_test;                  // Save it without testing.
static portMUX_TYPE s_status_lock = portMUX_INITIALIZER_UNLOCKED; // Guards s_status.
static prov_link_status_t s_status;           // Progress of the last job.
static volatile bool s_configured;            // A Wi-Fi network is stored.
static prov_upload_kind_t s_upload_kind;      // Upload being written.
static psa_hash_operation_t s_hash;           // SHA-256 of its bytes so far.
static char s_model_id[WSM_MAX_ID_LEN + 1];   // Model that will run; setup only.
static uint8_t s_model_hash[8];               // Start of its SHA-256.
static prov_model_source_t s_model_source;    // Where it comes from.

static uint32_t now_ms(void) { return (uint32_t)(esp_timer_get_time() / 1000); }

// ------------------------------------------------------------------------------------------
// Model in use
// ------------------------------------------------------------------------------------------

static uint8_t hex_digit(char c) { return (uint8_t)(c <= '9' ? c - '0' : c - 'a' + 10); }

static void set_model(const char *id, const char *hash, prov_model_source_t source)
{
    snprintf(s_model_id, sizeof(s_model_id), "%s", id);
    memset(s_model_hash, 0, sizeof(s_model_hash));
    if (strlen(hash) == 2 * sizeof(s_model_hash))
        for (size_t i = 0; i < sizeof(s_model_hash); ++i)
            s_model_hash[i] = (uint8_t)(hex_digit(hash[2 * i]) << 4 | hex_digit(hash[2 * i + 1]));
    s_model_source = source;
}

// Outside setup the detector holds the model; in setup nothing runs, so load it and let go.
static void refresh_model(void)
{
    if (s_setup_mode) {
        model_store_model_t model;            // Package that the next boot would run.
        if (model_store_load(&model) != ESP_OK) {
            set_model("", "", PROV_MODEL_NONE);
            return;
        }
        set_model(model.package.model_id, model.hash,
                  model.source == MODEL_SOURCE_UPLOADED ? PROV_MODEL_UPLOADED : PROV_MODEL_BUILT_IN);
        model_store_release(&model);
        return;
    }
    inference_status_t inference;             // Detector state.
    inference_get_status(&inference);
    set_model(inference.model_id, inference.model_hash,
              !inference.enabled ? PROV_MODEL_NONE
              : strcmp(inference.model_source, "uploaded") == 0 ? PROV_MODEL_UPLOADED : PROV_MODEL_BUILT_IN);
}

// ------------------------------------------------------------------------------------------
// Jobs: the Wi-Fi test takes seconds, so it runs in its own task
// ------------------------------------------------------------------------------------------

static void set_state(prov_state_t state, prov_wifi_error_t wifi_error, uint16_t http_status, uint8_t backend_error)
{
    taskENTER_CRITICAL(&s_status_lock);
    s_status.state = (uint8_t)state;
    s_status.wifi_error = (uint8_t)wifi_error;
    s_status.backend_http_status = http_status;
    s_status.backend_error = backend_error;
    taskEXIT_CRITICAL(&s_status_lock);
}

static void run_commit(void)
{
    if (!s_job_skip_test) {
        prov_wifi_error_t error = setup_wifi_join(s_job_config.wifi_ssid, s_job_config.wifi_password,
                                                  CONFIG_WISENTRY_WIFI_TEST_TIMEOUT_S * 1000u);
        if (error != PROV_WIFI_ERROR_NONE) {
            set_state(PROV_STATE_WIFI_FAILED, error, 0, 0); // Nothing is saved.
            return;
        }
        set_state(PROV_STATE_WIFI_CONNECTED, PROV_WIFI_ERROR_NONE, 0, 0);
    }
    esp_err_t err = config_store_save(&s_job_config, s_job_fields);
    if (err != ESP_OK) {
        ESP_LOGE(TAG, "cannot save the configuration: %s", esp_err_to_name(err));
        set_state(PROV_STATE_SAVE_FAILED, PROV_WIFI_ERROR_NONE, 0, 0);
        return;
    }
    s_configured = true;
    if (s_job_skip_test) {
        set_state(PROV_STATE_CONFIGURED, PROV_WIFI_ERROR_NONE, 0, 0);
        return;
    }
    if (!s_job_config.backend_valid) {
        set_state(PROV_STATE_LOCAL_ONLY, PROV_WIFI_ERROR_NONE, 0, 0);
        return;
    }
    set_state(PROV_STATE_BACKEND_CHECKING, PROV_WIFI_ERROR_NONE, 0, 0);
    setup_wifi_link_t link = { 0 };           // Reported in the check heartbeat.
    (void)setup_wifi_get_link(&link);
    uint16_t http_status = 0;                 // Answer of the backend.
    uplink_check_t check = uplink_check_backend(&s_job_config, link.rssi, link.channel, &http_status);
    set_state(check == UPLINK_CHECK_OK ? PROV_STATE_ONLINE : PROV_STATE_BACKEND_FAILED, PROV_WIFI_ERROR_NONE,
              http_status, (uint8_t)check);
}

static void run_probe(void)
{
    device_config_t config;                   // Stored configuration.
    if (config_store_load(&config) != ESP_OK)
        return;
    if (setup_wifi_join(config.wifi_ssid, config.wifi_password, CONFIG_WISENTRY_WIFI_TEST_TIMEOUT_S * 1000u) !=
        PROV_WIFI_ERROR_NONE)
        return;
    ESP_LOGW(TAG, "%s works again", config.wifi_ssid);
    if (setup_service_idle_ms() >= PROBE_QUIET_MS) // Someone may have started using setup meanwhile.
        restart_receiver(SETUP_REASON_NONE, 0);
}

static void worker_task(void *argument)
{
    (void)argument;
    for (;;) {
        (void)ulTaskNotifyTake(pdTRUE, portMAX_DELAY);
        if (s_job == JOB_COMMIT)
            run_commit();
        else
            run_probe();
        memset(&s_job_config, 0, sizeof(s_job_config)); // Do not keep the password in RAM.
        s_busy = false;
    }
}

void setup_service_probe_wifi(void)
{
    if (xSemaphoreTake(s_lock, 0) != pdTRUE)
        return;                               // A request is being answered.
    if (!s_busy && s_session.upload.kind == PROV_UPLOAD_NONE && setup_service_idle_ms() >= PROBE_QUIET_MS) {
        s_busy = true;
        s_job = JOB_PROBE;
        xTaskNotifyGive(s_worker);
    }
    xSemaphoreGive(s_lock);
}

// ------------------------------------------------------------------------------------------
// Hooks of the setup messages (called with s_lock held)
// ------------------------------------------------------------------------------------------

static void hook_get_info(void *context, prov_info_t *info)
{
    (void)context;
    const esp_app_desc_t *app = esp_app_get_description(); // Description of the running firmware.
    if (!s_setup_mode)
        refresh_model();
    info->device_id = config_store_device_id();
    info->firmware_version = app->version;
    info->project_name = app->project_name;
    info->model_id = s_model_id;
    info->model_source = (uint8_t)s_model_source;
    memcpy(info->model_hash, s_model_hash, sizeof(info->model_hash));
    info->max_model_size = model_upload_max_size();
    info->max_firmware_size = firmware_update_max_size();
}

static void hook_get_status(void *context, prov_link_status_t *status)
{
    (void)context;
    if (s_setup_mode) {
        taskENTER_CRITICAL(&s_status_lock);
        *status = s_status;
        taskEXIT_CRITICAL(&s_status_lock);
        setup_wifi_link_t link;               // Current connection.
        status->connected = setup_wifi_get_link(&link);
        if (status->connected) {
            memcpy(status->ipv4, link.ipv4, sizeof(status->ipv4));
            status->rssi = link.rssi;
            status->wifi_channel = link.channel;
        }
        return;
    }
    memset(status, 0, sizeof(*status));
    status->state = PROV_STATE_WIFI_CONNECTING;
    if (!wifi_connection_is_connected())
        return;
    status->state = PROV_STATE_DETECTING;
    esp_netif_ip_info_t ip = { 0 };           // Address of the station interface.
    esp_netif_t *netif = esp_netif_get_handle_from_ifkey("WIFI_STA_DEF"); // Created by wifi_connection.c.
    status->connected = netif != NULL && esp_netif_get_ip_info(netif, &ip) == ESP_OK &&
                        wifi_connection_get_ap_info(&status->rssi, &status->wifi_channel) == ESP_OK;
    memcpy(status->ipv4, &ip.ip.addr, sizeof(status->ipv4));
}

static void hook_get_config(void *context, device_config_t *config)
{
    (void)context;
    (void)config_store_load(config);
}

static prov_status_t hook_commit(void *context, const device_config_t *config, uint32_t fields, bool skip_test)
{
    (void)context;
    if (s_busy)
        return PROV_STATUS_BUSY;
    s_busy = true;
    s_job = JOB_COMMIT;
    s_job_config = *config;
    s_job_fields = fields;
    s_job_skip_test = skip_test;
    set_state(PROV_STATE_WIFI_CONNECTING, PROV_WIFI_ERROR_NONE, 0, 0);
    xTaskNotifyGive(s_worker);
    return PROV_STATUS_OK;
}

static prov_status_t hook_upload_begin(void *context, prov_upload_kind_t kind, uint32_t size)
{
    (void)context;
    (void)size;
    if (s_busy)
        return PROV_STATUS_BUSY;              // A Wi-Fi test competes with BLE for the radio.
    setup_wifi_leave();
    s_hash = psa_hash_operation_init();
    if (psa_hash_setup(&s_hash, PSA_ALG_SHA_256) != PSA_SUCCESS)
        return PROV_STATUS_STORAGE_ERROR;
    prov_status_t status = kind == PROV_UPLOAD_MODEL ? model_upload_begin() : firmware_update_begin();
    if (status != PROV_STATUS_OK) {
        (void)psa_hash_abort(&s_hash);
        return status;
    }
    s_upload_kind = kind;
    return PROV_STATUS_OK;
}

static prov_status_t hook_upload_write(void *context, uint32_t offset, const uint8_t *data, size_t length)
{
    (void)context;
    if (psa_hash_update(&s_hash, data, length) != PSA_SUCCESS)
        return PROV_STATUS_STORAGE_ERROR;
    return s_upload_kind == PROV_UPLOAD_MODEL ? model_upload_write(offset, data, length)
                                              : firmware_update_write(offset, data, length);
}

static void hook_upload_abort(void *context)
{
    (void)context;
    (void)psa_hash_abort(&s_hash);
    if (s_upload_kind == PROV_UPLOAD_FIRMWARE)
        firmware_update_abort();
    else
        refresh_model();                      // The upload already replaced the previous model.
    s_upload_kind = PROV_UPLOAD_NONE;
}

static prov_status_t hook_upload_finish(void *context, const uint8_t sha256[PROV_SHA256_SIZE], char *id, size_t id_size)
{
    uint8_t digest[PROV_SHA256_SIZE];         // SHA-256 of the received bytes.
    size_t digest_length = 0;                 // Bytes written to digest.
    if (psa_hash_finish(&s_hash, digest, sizeof(digest), &digest_length) != PSA_SUCCESS ||
        digest_length != sizeof(digest) || memcmp(digest, sha256, sizeof(digest)) != 0) {
        hook_upload_abort(context);
        return PROV_STATUS_BAD_HASH;
    }
    prov_status_t status = s_upload_kind == PROV_UPLOAD_MODEL ? model_upload_finish(id, id_size)
                                                              : firmware_update_finish(id, id_size);
    if (s_upload_kind == PROV_UPLOAD_MODEL)
        refresh_model();
    s_upload_kind = PROV_UPLOAD_NONE;
    return status;
}

static prov_status_t hook_use_default_model(void *context)
{
    (void)context;
    prov_status_t status = model_upload_use_default();
    refresh_model();
    return status;
}

static prov_status_t hook_factory_reset(void *context)
{
    (void)context;
    if (s_busy)
        return PROV_STATUS_BUSY;
    uplink_discard_pending();                 // The next owner must not get these alerts.
    return config_store_erase() == ESP_OK ? PROV_STATUS_OK : PROV_STATUS_STORAGE_ERROR;
}

static bool hook_get_label(void *context, char label[PROV_LABEL_CODE_LENGTH + 1])
{
    (void)context;
    const char *code = label_code_get();
    if (code[0] == '\0')
        return false;
    memcpy(label, code, PROV_LABEL_CODE_LENGTH + 1);
    return true;
}

static const prov_hooks_t HOOKS = {
    .get_info = hook_get_info,
    .get_status = hook_get_status,
    .get_config = hook_get_config,
    .commit = hook_commit,
    .upload_begin = hook_upload_begin,
    .upload_write = hook_upload_write,
    .upload_finish = hook_upload_finish,
    .upload_abort = hook_upload_abort,
    .use_default_model = hook_use_default_model,
    .factory_reset = hook_factory_reset,
    .get_label = hook_get_label,
};

// ------------------------------------------------------------------------------------------
// Public interface
// ------------------------------------------------------------------------------------------

size_t setup_service_handle(prov_transport_t transport, const uint8_t *request, size_t length,
                            uint8_t *response, size_t capacity)
{
    xSemaphoreTake(s_lock, portMAX_DELAY);
    s_last_request_ms = now_ms();
    size_t size = prov_handle(&s_session, transport, request, length, response, capacity);
    prov_action_t action = prov_take_action(&s_session);
    s_last_request_ms = now_ms();             // The request itself may have taken a while.
    xSemaphoreGive(s_lock);
    if (action == PROV_ACTION_RESTART)
        restart_receiver(SETUP_REASON_NONE, RESTART_DELAY_MS);
    else if (action == PROV_ACTION_RESTART_TO_SETUP)
        restart_receiver(SETUP_REASON_USB, RESTART_DELAY_MS);
    return size;
}

size_t setup_service_handle_usb(const uint8_t *request, size_t length, uint8_t *response, size_t capacity)
{
    return setup_service_handle(PROV_TRANSPORT_USB, request, length, response, capacity);
}

bool setup_service_configured(void) { return s_configured; }
bool setup_service_connecting(void) { return s_busy; }
uint32_t setup_service_idle_ms(void) { return now_ms() - s_last_request_ms; }

esp_err_t setup_service_start(bool setup_mode, bool root_code)
{
    if (psa_crypto_init() != PSA_SUCCESS)
        return ESP_FAIL;
    s_setup_mode = setup_mode;
    s_last_request_ms = now_ms();
    s_lock = xSemaphoreCreateMutex();
    if (s_lock == NULL)
        return ESP_ERR_NO_MEM;
    device_config_t config;                   // Configuration in use.
    esp_err_t err = config_store_load(&config);
    if (err != ESP_OK)
        return err;
    s_configured = config_valid_ssid(config.wifi_ssid);
    set_state(config.provisioned ? PROV_STATE_CONFIGURED : PROV_STATE_UNCONFIGURED, PROV_WIFI_ERROR_NONE, 0, 0);
    prov_session_init(&s_session, &HOOKS, NULL, setup_mode, config_store_allows_http());
    s_session.label_over_ble = root_code;
    if (!setup_mode)
        return ESP_OK;
    refresh_model();
    return xTaskCreate(worker_task, "setup_worker", WORKER_STACK, NULL, 3, &s_worker) == pdPASS ? ESP_OK
                                                                                                 : ESP_ERR_NO_MEM;
}
