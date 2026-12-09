#include "prov_protocol.h"

#include <string.h>

#define HEADER_SIZE 2u                         // Request: op, request id.
#define RESPONSE_HEADER_SIZE 3u                // Response: op | 0x80, request id, status.
#define RESPONSE_BIT 0x80u

// ------------------------------------------------------------------------------------------
// Bytes
// ------------------------------------------------------------------------------------------

typedef struct {
    uint8_t *data;                             // Response buffer.
    size_t capacity;                           // Its size.
    size_t length;                             // Bytes written.
    bool overflow;                             // Something did not fit.
} writer_t;

static void put_bytes(writer_t *writer, const void *data, size_t length)
{
    if (length > writer->capacity - writer->length) {
        writer->overflow = true;
        return;
    }
    if (length)
        memcpy(writer->data + writer->length, data, length);
    writer->length += length;
}

static void put_u8(writer_t *writer, uint8_t value) { put_bytes(writer, &value, 1); }

static void put_le(writer_t *writer, uint32_t value, size_t width)
{
    for (size_t i = 0; i < width; ++i)
        put_u8(writer, (uint8_t)(value >> (8 * i)));
}

static uint32_t get_u32(const uint8_t *data)
{
    return (uint32_t)data[0] | ((uint32_t)data[1] << 8) | ((uint32_t)data[2] << 16) | ((uint32_t)data[3] << 24);
}

static void tlv_bytes(writer_t *writer, uint8_t type, const void *data, size_t length)
{
    put_u8(writer, type);
    put_u8(writer, (uint8_t)length);
    put_bytes(writer, data, length);
}

static void tlv_string(writer_t *writer, uint8_t type, const char *text)
{
    size_t length = text ? strlen(text) : 0;   // Every string here is shorter than 256 bytes.
    tlv_bytes(writer, type, text, length < 255 ? length : 255);
}

static void tlv_int(writer_t *writer, uint8_t type, uint32_t value, size_t width)
{
    put_u8(writer, type);
    put_u8(writer, (uint8_t)width);
    put_le(writer, value, width);
}

// ------------------------------------------------------------------------------------------
// Configuration
// ------------------------------------------------------------------------------------------

typedef struct {
    uint32_t bit;                              // CONFIG_FIELD_* of the field, or 0 if unknown.
    char *target;                              // String inside the configuration, or NULL.
    size_t size;                               // Its buffer size.
} field_slot_t;

static field_slot_t config_slot(device_config_t *config, uint8_t type)
{
    switch (type) {
    case PROV_CONFIG_WIFI_SSID:
        return (field_slot_t){ CONFIG_FIELD_SSID, config->wifi_ssid, sizeof(config->wifi_ssid) };
    case PROV_CONFIG_WIFI_PASSWORD:
        return (field_slot_t){ CONFIG_FIELD_PASSWORD, config->wifi_password, sizeof(config->wifi_password) };
    case PROV_CONFIG_BACKEND_URL:
        return (field_slot_t){ CONFIG_FIELD_URL, config->backend_url, sizeof(config->backend_url) };
    case PROV_CONFIG_DEVICE_TOKEN:
        return (field_slot_t){ CONFIG_FIELD_TOKEN, config->device_token, sizeof(config->device_token) };
    case PROV_CONFIG_ROOM_ID:
        return (field_slot_t){ CONFIG_FIELD_ROOM_ID, config->room_id, sizeof(config->room_id) };
    case PROV_CONFIG_ROOM_NAME:
        return (field_slot_t){ CONFIG_FIELD_ROOM_NAME, config->room_name, sizeof(config->room_name) };
    case PROV_CONFIG_HEARTBEAT_INTERVAL:
        return (field_slot_t){ CONFIG_FIELD_HEARTBEAT, NULL, 0 };
    default:
        return (field_slot_t){ 0, NULL, 0 };
    }
}

static bool field_valid(const device_config_t *config, uint8_t type, bool allow_http)
{
    switch (type) {
    case PROV_CONFIG_WIFI_SSID: return config_valid_ssid(config->wifi_ssid);
    case PROV_CONFIG_WIFI_PASSWORD: return config_valid_password(config->wifi_password);
    // An empty URL or token removes the backend: alarms then stay on the receiver.
    case PROV_CONFIG_BACKEND_URL:
        return config->backend_url[0] == '\0' || config_valid_backend_url(config->backend_url, allow_http);
    case PROV_CONFIG_DEVICE_TOKEN:
        return config->device_token[0] == '\0' || config_valid_token(config->device_token);
    case PROV_CONFIG_ROOM_ID: return config_valid_room_id(config->room_id);
    case PROV_CONFIG_ROOM_NAME: return config_valid_room_name(config->room_name);
    case PROV_CONFIG_HEARTBEAT_INTERVAL: return config_valid_heartbeat(config->heartbeat_interval_s);
    default: return false;
    }
}

// SET_CONFIG: all fields are stored, or none when one is wrong.
static prov_status_t set_config(prov_session_t *session, const uint8_t *payload, size_t length, uint8_t *bad_field)
{
    if (length == 0)
        return PROV_STATUS_BAD_REQUEST;
    device_config_t next = session->pending;   // Working copy, kept only when everything is valid.
    uint32_t fields = session->pending_fields;
    for (size_t offset = 0; offset < length;) {
        if (length - offset < 2 || length - offset - 2 < payload[offset + 1])
            return PROV_STATUS_BAD_REQUEST;
        uint8_t type = payload[offset];
        size_t size = payload[offset + 1];
        const uint8_t *value = payload + offset + 2;
        offset += 2 + size;
        *bad_field = type;
        field_slot_t slot = config_slot(&next, type);
        if (slot.bit == 0)
            return PROV_STATUS_INVALID_FIELD;
        if (slot.target != NULL) {
            if (size >= slot.size || memchr(value, '\0', size) != NULL)
                return PROV_STATUS_INVALID_FIELD;
            memcpy(slot.target, value, size);
            slot.target[size] = '\0';
        } else {
            if (size != 2)
                return PROV_STATUS_INVALID_FIELD;
            next.heartbeat_interval_s = (uint16_t)(value[0] | (value[1] << 8));
        }
        if (!field_valid(&next, type, session->allow_http))
            return PROV_STATUS_INVALID_FIELD;
        fields |= slot.bit;
    }
    session->pending = next;
    session->pending_fields = fields;
    return PROV_STATUS_OK;
}

// Copy the pending fields over `config`.
static void apply_pending(const prov_session_t *session, device_config_t *config)
{
    device_config_t source = session->pending; // config_slot needs a writable configuration.
    for (uint8_t type = PROV_CONFIG_WIFI_SSID; type <= PROV_CONFIG_ROOM_NAME; ++type) {
        field_slot_t to = config_slot(config, type);
        field_slot_t from = config_slot(&source, type);
        if (session->pending_fields & to.bit)
            memcpy(to.target, from.target, to.size);
    }
    if (session->pending_fields & CONFIG_FIELD_HEARTBEAT)
        config->heartbeat_interval_s = source.heartbeat_interval_s;
}

static prov_status_t commit_config(prov_session_t *session, const uint8_t *payload, size_t length, uint8_t *bad_field)
{
    if (length > 1 || (length == 1 && (payload[0] & ~PROV_COMMIT_SKIP_TEST)))
        return PROV_STATUS_BAD_REQUEST;
    bool skip_test = length == 1 && (payload[0] & PROV_COMMIT_SKIP_TEST);
    device_config_t config;                    // Configuration in use plus the pending fields.
    session->hooks->get_config(session->context, &config);
    apply_pending(session, &config);
    uint32_t fields = session->pending_fields;
    if (!(fields & CONFIG_FIELD_ROOM_NAME) && (fields & CONFIG_FIELD_ROOM_ID)) {
        memset(config.room_name, 0, sizeof(config.room_name)); // A new room without a name uses its ID.
        memcpy(config.room_name, config.room_id, strlen(config.room_id));
        fields |= CONFIG_FIELD_ROOM_NAME;
    }
    static const uint8_t required[] = { PROV_CONFIG_WIFI_SSID, PROV_CONFIG_WIFI_PASSWORD, PROV_CONFIG_ROOM_ID,
                                        PROV_CONFIG_BACKEND_URL, PROV_CONFIG_DEVICE_TOKEN };
    for (size_t i = 0; i < sizeof(required); ++i) {
        *bad_field = required[i];
        if (!field_valid(&config, required[i], session->allow_http))
            return PROV_STATUS_INVALID_FIELD;
    }
    // A backend needs both its URL and its token, or neither.
    if ((config.backend_url[0] == '\0') != (config.device_token[0] == '\0')) {
        *bad_field = config.backend_url[0] == '\0' ? PROV_CONFIG_BACKEND_URL : PROV_CONFIG_DEVICE_TOKEN;
        return PROV_STATUS_INVALID_FIELD;
    }
    config.backend_valid = config.backend_url[0] != '\0';
    prov_status_t status = session->hooks->commit(session->context, &config, fields, skip_test);
    if (status == PROV_STATUS_OK) {
        memset(&session->pending, 0, sizeof(session->pending)); // Do not keep the password in RAM.
        session->pending_fields = 0;
    }
    return status;
}

// ------------------------------------------------------------------------------------------
// Uploads
// ------------------------------------------------------------------------------------------

static void close_upload(prov_session_t *session)
{
    memset(&session->upload, 0, sizeof(session->upload));
}

static void abort_upload(prov_session_t *session)
{
    if (session->upload.kind != PROV_UPLOAD_NONE)
        session->hooks->upload_abort(session->context);
    close_upload(session);
}

static size_t max_request(prov_transport_t transport)
{
    return transport == PROV_TRANSPORT_BLE ? PROV_MAX_REQUEST_BLE : PROV_MAX_REQUEST_USB;
}

static prov_status_t upload_begin(prov_session_t *session, prov_transport_t transport, const uint8_t *payload,
                                  size_t length, writer_t *writer)
{
    if (length != 5 + PROV_SHA256_SIZE)
        return PROV_STATUS_BAD_REQUEST;
    prov_upload_kind_t kind = (prov_upload_kind_t)payload[0];
    uint32_t size = get_u32(payload + 1);
    const uint8_t *sha256 = payload + 5;
    if ((kind != PROV_UPLOAD_MODEL && kind != PROV_UPLOAD_FIRMWARE) || size == 0)
        return PROV_STATUS_BAD_REQUEST;
    prov_info_t info = { 0 };                  // Only the size limits are used.
    session->hooks->get_info(session->context, &info);
    if (size > (kind == PROV_UPLOAD_MODEL ? info.max_model_size : info.max_firmware_size))
        return PROV_STATUS_TOO_LARGE;

    prov_upload_t *upload = &session->upload;
    // The same file again resumes where it stopped, for example after a lost connection.
    bool resume = upload->kind == kind && upload->size == size &&
                  memcmp(upload->sha256, sha256, PROV_SHA256_SIZE) == 0;
    if (!resume) {
        abort_upload(session);
        prov_status_t status = session->hooks->upload_begin(session->context, kind, size);
        if (status != PROV_STATUS_OK)
            return status;
        upload->kind = kind;
        upload->size = size;
        memcpy(upload->sha256, sha256, PROV_SHA256_SIZE);
    }
    put_le(writer, (uint32_t)(max_request(transport) - PROV_CHUNK_OVERHEAD), 2);
    put_le(writer, upload->next, 4);
    return PROV_STATUS_OK;
}

static prov_status_t upload_chunk(prov_session_t *session, const uint8_t *payload, size_t length, writer_t *writer)
{
    prov_upload_t *upload = &session->upload;
    if (upload->kind == PROV_UPLOAD_NONE)
        return PROV_STATUS_NOT_ALLOWED;
    if (length < 5)
        return PROV_STATUS_BAD_REQUEST;
    uint32_t offset = get_u32(payload);
    size_t count = length - 4;
    // A repeated chunk (its response was lost) is acknowledged again without writing.
    bool repeated = upload->next != 0 && offset == upload->last_offset && offset + count == upload->next;
    if (!repeated) {
        if (offset != upload->next) {
            put_le(writer, upload->next, 4);
            return PROV_STATUS_BAD_OFFSET;
        }
        if (count > upload->size - upload->next)
            return PROV_STATUS_BAD_REQUEST;
        prov_status_t status = session->hooks->upload_write(session->context, offset, payload + 4, count);
        if (status != PROV_STATUS_OK) {
            abort_upload(session);
            return status;
        }
        upload->last_offset = offset;
        upload->next += (uint32_t)count;
    }
    put_le(writer, upload->next, 4);
    return PROV_STATUS_OK;
}

static prov_status_t upload_commit(prov_session_t *session, size_t length, writer_t *writer)
{
    prov_upload_t *upload = &session->upload;
    if (length != 0)
        return PROV_STATUS_BAD_REQUEST;
    if (upload->kind == PROV_UPLOAD_NONE)
        return PROV_STATUS_NOT_ALLOWED;
    if (upload->next != upload->size) {
        put_le(writer, upload->next, 4);
        return PROV_STATUS_BAD_OFFSET;
    }
    char id[65] = "";                          // Model ID or firmware version.
    prov_status_t status = session->hooks->upload_finish(session->context, upload->sha256, id, sizeof(id));
    close_upload(session);                     // Finished or refused: the hook released it.
    if (status == PROV_STATUS_OK) {
        size_t id_length = strlen(id);
        put_u8(writer, (uint8_t)id_length);
        put_bytes(writer, id, id_length);
    }
    return status;
}

// ------------------------------------------------------------------------------------------
// Information
// ------------------------------------------------------------------------------------------

static void write_info(prov_session_t *session, prov_transport_t transport, writer_t *writer)
{
    prov_info_t info = { 0 };
    device_config_t config;                    // Configuration in use.
    session->hooks->get_info(session->context, &info);
    session->hooks->get_config(session->context, &config);
    tlv_int(writer, PROV_INFO_PROTOCOL_VERSION, PROV_PROTOCOL_VERSION, 1);
    tlv_string(writer, PROV_INFO_DEVICE_ID, info.device_id);
    tlv_string(writer, PROV_INFO_FIRMWARE_VERSION, info.firmware_version);
    tlv_string(writer, PROV_INFO_PROJECT_NAME, info.project_name);
    tlv_int(writer, PROV_INFO_SETUP_MODE, session->setup_mode ? 1 : 0, 1);
    tlv_int(writer, PROV_INFO_CONFIGURED, config.provisioned ? 1 : 0, 1);
    tlv_string(writer, PROV_INFO_MODEL_ID, info.model_id);
    tlv_int(writer, PROV_INFO_MODEL_SOURCE, info.model_source, 1);
    tlv_bytes(writer, PROV_INFO_MODEL_HASH, info.model_hash, sizeof(info.model_hash));
    tlv_int(writer, PROV_INFO_MAX_MESSAGE, (uint32_t)max_request(transport), 2);
    tlv_int(writer, PROV_INFO_MAX_MODEL_SIZE, info.max_model_size, 4);
    tlv_int(writer, PROV_INFO_MAX_FIRMWARE_SIZE, info.max_firmware_size, 4);
    if (config.provisioned) {                  // Never the password or the token.
        tlv_string(writer, PROV_INFO_WIFI_SSID, config.wifi_ssid);
        tlv_string(writer, PROV_INFO_ROOM_ID, config.room_id);
        tlv_string(writer, PROV_INFO_ROOM_NAME, config.room_name);
        tlv_string(writer, PROV_INFO_BACKEND_URL, config.backend_url);
    }
}

static void write_status(prov_session_t *session, writer_t *writer)
{
    prov_link_status_t status = { 0 };
    session->hooks->get_status(session->context, &status);
    tlv_int(writer, PROV_FIELD_STATE, status.state, 1);
    tlv_int(writer, PROV_FIELD_WIFI_ERROR, status.wifi_error, 1);
    if (status.connected) {
        tlv_bytes(writer, PROV_FIELD_IPV4, status.ipv4, sizeof(status.ipv4));
        tlv_int(writer, PROV_FIELD_RSSI, (uint8_t)status.rssi, 1);
        tlv_int(writer, PROV_FIELD_WIFI_CHANNEL, status.wifi_channel, 1);
    }
    tlv_int(writer, PROV_FIELD_BACKEND_HTTP_STATUS, status.backend_http_status, 2);
    tlv_int(writer, PROV_FIELD_BACKEND_ERROR, status.backend_error, 1);
    if (session->upload.kind != PROV_UPLOAD_NONE) {
        tlv_int(writer, PROV_FIELD_UPLOAD_KIND, session->upload.kind, 1);
        tlv_int(writer, PROV_FIELD_UPLOAD_OFFSET, session->upload.next, 4);
        tlv_int(writer, PROV_FIELD_UPLOAD_SIZE, session->upload.size, 4);
    }
}

// ------------------------------------------------------------------------------------------
// Dispatch
// ------------------------------------------------------------------------------------------

// A commit is between its start and its NVS write: restarting now would lose it.
static bool commit_running(prov_session_t *session)
{
    prov_link_status_t status = { 0 };
    session->hooks->get_status(session->context, &status);
    return status.state == PROV_STATE_WIFI_CONNECTING || status.state == PROV_STATE_WIFI_CONNECTED;
}

// Requests that also work outside setup (USB only: BLE is off then).
static bool works_outside_setup(uint8_t op)
{
    return op == PROV_OP_GET_INFO || op == PROV_OP_GET_STATUS || op == PROV_OP_ENTER_SETUP || op == PROV_OP_GET_LABEL;
}

static prov_status_t dispatch(prov_session_t *session, prov_transport_t transport, uint8_t op, const uint8_t *payload,
                              size_t length, writer_t *writer)
{
    const prov_hooks_t *hooks = session->hooks;
    uint8_t bad_field = 0;                     // Reported with INVALID_FIELD.
    prov_status_t status;

    if (op < PROV_OP_GET_INFO || op > PROV_OP_GET_LABEL)
        return PROV_STATUS_UNKNOWN_OP;
    if (!session->setup_mode && !works_outside_setup(op))
        return PROV_STATUS_SETUP_REQUIRED;

    switch (op) {
    case PROV_OP_GET_INFO:
        if (length != 0)
            return PROV_STATUS_BAD_REQUEST;
        write_info(session, transport, writer);
        return PROV_STATUS_OK;
    case PROV_OP_GET_STATUS:
        if (length != 0)
            return PROV_STATUS_BAD_REQUEST;
        write_status(session, writer);
        return PROV_STATUS_OK;
    case PROV_OP_SET_CONFIG:
        status = set_config(session, payload, length, &bad_field);
        if (status == PROV_STATUS_INVALID_FIELD)
            put_u8(writer, bad_field);
        return status;
    case PROV_OP_COMMIT_CONFIG:
        status = commit_config(session, payload, length, &bad_field);
        if (status == PROV_STATUS_INVALID_FIELD)
            put_u8(writer, bad_field);
        return status;
    case PROV_OP_UPLOAD_BEGIN:
        return upload_begin(session, transport, payload, length, writer);
    case PROV_OP_UPLOAD_CHUNK:
        return upload_chunk(session, payload, length, writer);
    case PROV_OP_UPLOAD_COMMIT:
        return upload_commit(session, length, writer);
    case PROV_OP_UPLOAD_ABORT:
        if (length != 0)
            return PROV_STATUS_BAD_REQUEST;
        abort_upload(session);
        return PROV_STATUS_OK;
    case PROV_OP_USE_DEFAULT_MODEL:
        if (length != 0)
            return PROV_STATUS_BAD_REQUEST;
        if (session->upload.kind == PROV_UPLOAD_MODEL)
            abort_upload(session);
        return hooks->use_default_model(session->context);
    case PROV_OP_FINISH:
        if (length != 0)
            return PROV_STATUS_BAD_REQUEST;
        if (commit_running(session))
            return PROV_STATUS_BUSY;
        abort_upload(session);
        session->action = PROV_ACTION_RESTART;
        return PROV_STATUS_OK;
    case PROV_OP_FACTORY_RESET:
        if (length != 4 || memcmp(payload, "RSET", 4) != 0)
            return PROV_STATUS_BAD_REQUEST;
        if (commit_running(session))
            return PROV_STATUS_BUSY;
        abort_upload(session);
        status = hooks->factory_reset(session->context);
        if (status == PROV_STATUS_OK)
            session->action = PROV_ACTION_RESTART;
        return status;
    case PROV_OP_ENTER_SETUP:
        if (length != 0)
            return PROV_STATUS_BAD_REQUEST;
        if (transport != PROV_TRANSPORT_USB)
            return PROV_STATUS_NOT_ALLOWED;
        if (!session->setup_mode)
            session->action = PROV_ACTION_RESTART_TO_SETUP;
        return PROV_STATUS_OK;
    default: {                                 // PROV_OP_GET_LABEL.
        char label[PROV_LABEL_CODE_LENGTH + 1] = ""; // Code printed on the device label.
        if (length != 0)
            return PROV_STATUS_BAD_REQUEST;
        if (transport != PROV_TRANSPORT_USB && !session->label_over_ble)
            return PROV_STATUS_NOT_ALLOWED;
        if (!hooks->get_label(session->context, label))
            return PROV_STATUS_STORAGE_ERROR;
        put_bytes(writer, label, PROV_LABEL_CODE_LENGTH);
        return PROV_STATUS_OK;
    }
    }
}

void prov_session_init(prov_session_t *session, const prov_hooks_t *hooks, void *context, bool setup_mode,
                       bool allow_http)
{
    memset(session, 0, sizeof(*session));
    session->hooks = hooks;
    session->context = context;
    session->setup_mode = setup_mode;
    session->allow_http = allow_http;
}

bool prov_has_root_hint(const uint8_t *message, size_t length)
{
    return length >= PROV_ROOT_HINT_SIZE &&
           memcmp(message + length - PROV_ROOT_HINT_SIZE, PROV_ROOT_HINT, PROV_ROOT_HINT_SIZE) == 0;
}

size_t prov_handle(prov_session_t *session, prov_transport_t transport, const uint8_t *request, size_t length,
                   uint8_t *response, size_t capacity)
{
    if (response == NULL || capacity < RESPONSE_HEADER_SIZE)
        return 0;
    uint8_t op = length >= 1 ? request[0] : 0;
    uint8_t request_id = length >= 2 ? request[1] : 0;
    writer_t writer = { response, capacity, RESPONSE_HEADER_SIZE, false };
    prov_status_t status = length < HEADER_SIZE || length > max_request(transport)
        ? PROV_STATUS_BAD_REQUEST
        : dispatch(session, transport, op, request + HEADER_SIZE, length - HEADER_SIZE, &writer);
    if (writer.overflow) {                     // Cannot happen within the documented limits.
        writer.length = RESPONSE_HEADER_SIZE;
        status = PROV_STATUS_BAD_REQUEST;
    }
    response[0] = (uint8_t)(op | RESPONSE_BIT);
    response[1] = request_id;
    response[2] = (uint8_t)status;
    return writer.length;
}

prov_action_t prov_take_action(prov_session_t *session)
{
    prov_action_t action = session->action;
    session->action = PROV_ACTION_NONE;
    return action;
}
