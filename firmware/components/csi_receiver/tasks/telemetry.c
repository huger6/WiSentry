#include <stdarg.h>
#include <stdbool.h>
#include <stdio.h>
#include <string.h>
#include "freertos/FreeRTOS.h"
#include "freertos/semphr.h"
#include "freertos/task.h"
#include "freertos/queue.h"
#include "esp_timer.h"
#include "esp_log.h"
#include "driver/usb_serial_jtag.h"
#include "tasks/csi_capture.h"
#include "tasks/telemetry.h"
#include "protocol_codec.h"
#include "csi_config.h"
#include "diagnostics.h"
#include "host_session.h"
#include "wifi_connection.h"
#include "traffic_generator.h"
#include "esp_app_desc.h"
#include "session_fsm.h"

struct telemetry_context
{
    QueueHandle_t queue;                   // Queue containing captured CSI slot indices.
    telemetry_stats_formatter_t formatter; // Optional callback that fills STAT fields.
};
static volatile uint32_t s_tx_drops; // Frames that could not be fully written to USB.
static SemaphoreHandle_t s_tx_mutex; // Serializes CSI, STAT, and LOG frame writes.
static bool send_frame(protocol_type_t type, const uint8_t *payload, uint16_t len, TickType_t timeout_ticks);
static QueueHandle_t s_command_queue;
static volatile bool s_session_running;
static volatile bool s_session_ready;
static volatile uint32_t s_session_epoch;
static uint32_t s_session_id;
static uint16_t s_heartbeat_timeout_ms;
static uint64_t s_last_heartbeat_us;
static uint8_t s_session_config[CONFIG_CSI_SESSION_MAX_CONFIG ? CONFIG_CSI_SESSION_MAX_CONFIG : 1];
static uint8_t s_session_config_len;
static uint8_t s_pending_reason;
static uint32_t s_ack_send_fail;
static volatile bool s_capture_always_on; // On-device detection needs CSI without a USB session.
static telemetry_frame_observer_t s_frame_observer; // Detector feed; NULL in the collector.
static telemetry_provision_handler_t s_provision_handler; // Setup requests; NULL without setup.

#define STATUS_REASON_NONE PROTOCOL_REASON_NONE
#define STATUS_REASON_HOST_STOP PROTOCOL_REASON_HOST_STOP
#define STATUS_REASON_HEARTBEAT_TIMEOUT PROTOCOL_REASON_HEARTBEAT_TIMEOUT
#define STATUS_REASON_WIFI_LOST PROTOCOL_REASON_WIFI_LOST
#define TELEMETRY_PROVISION_RESPONSE_MAX 512 // PROV_MAX_RESPONSE (docs/provisioning.md).
#define START_OK PROTOCOL_START_OK
#define START_NOT_READY PROTOCOL_START_NOT_READY
#define START_BUSY PROTOCOL_START_BUSY
#define START_BAD_CONFIG PROTOCOL_START_BAD_CONFIG

void telemetry_set_ready(bool ready) { s_session_ready = ready; }
void telemetry_set_capture_always_on(bool always_on) { s_capture_always_on = always_on; }
void telemetry_set_frame_observer(telemetry_frame_observer_t observer) { s_frame_observer = observer; }
void telemetry_set_provision_handler(telemetry_provision_handler_t handler) { s_provision_handler = handler; }
void telemetry_set_session_running(bool running) { s_session_running = running; }
void telemetry_reset_tx_drops(void) { s_tx_drops = 0; }

bool telemetry_send_control(uint8_t type, const uint8_t *payload, uint16_t length)
{
    return send_frame((protocol_type_t)type, payload, length, TELEMETRY_TX_TIMEOUT_TICKS);
}

// Encode and write one protocol frame, recording transport backpressure as a
// drop so it remains visible in subsequent STAT frames.
static bool send_frame(protocol_type_t type, const uint8_t *payload, uint16_t len,
                       TickType_t timeout_ticks)
{
    // Encoded frame buffer, guarded by s_tx_mutex. It is static because LOG frames
    // are sent from telemetry_vprintf on the stack of whichever task logged; a
    // 1 KB local here overflowed the telemetry task stack (protocol v2 panic).
    static uint8_t s_frame[PROTOCOL_FRAME_OVERHEAD + PROTOCOL_MAX_PAYLOAD];
    bool session_frame = type == PROTOCOL_CSI || type == PROTOCOL_STAT || type == PROTOCOL_LOG;
    uint32_t epoch = s_session_epoch;
    if (session_frame && !s_session_running)
        return false;
    if (s_tx_mutex == NULL || xSemaphoreTake(s_tx_mutex, timeout_ticks) != pdTRUE)
    {
        ++s_tx_drops;
        return false;
    }
    if (session_frame && (!s_session_running || epoch != s_session_epoch))
    {
        xSemaphoreGive(s_tx_mutex);
        return false;
    }
    size_t size = protocol_encode(type, payload, len, s_frame, sizeof(s_frame)); // Encoded size.
    if (!size)
    {
        ++s_tx_drops;
        xSemaphoreGive(s_tx_mutex);
        return false;
    }
    const uint8_t *frame = s_frame;
    size_t offset = 0;
    while (offset < size)
    {
        int written = usb_serial_jtag_write_bytes((const char *)frame + offset,
                                                  size - offset, timeout_ticks);
        if (written <= 0 || (size_t)written > size - offset)
        {
            ++s_tx_drops;
            xSemaphoreGive(s_tx_mutex);
            return false;
        }
        offset += (size_t)written;
    }
    xSemaphoreGive(s_tx_mutex);
    return true;
}

static void put_u32(uint8_t *p, uint32_t v)
{
    for (unsigned i = 0; i < 4; i++)
        p[i] = (uint8_t)(v >> (8 * i));
}
static void put_u64(uint8_t *p, uint64_t v)
{
    for (unsigned i = 0; i < 8; i++)
        p[i] = (uint8_t)(v >> (8 * i));
}
static uint32_t get_u32(const uint8_t *p) { return (uint32_t)p[0] | ((uint32_t)p[1] << 8) | ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24); }
static uint16_t get_u16(const uint8_t *p) { return (uint16_t)p[0] | ((uint16_t)p[1] << 8); }

static void send_status(uint8_t reason)
{
    host_session_diagnostics_t counters = host_session_get_diagnostics();
    protocol_status_t status = {
        .state = s_session_running ? PROTOCOL_STATE_RUNNING : PROTOCOL_STATE_IDLE,
        .wifi_connected = wifi_connection_is_connected() ? 1 : 0,
        .uptime_us = (uint64_t)esp_timer_get_time(),
        .reason = reason,
        .session_id = s_session_running ? s_session_id : 0,
        .rx_bytes = counters.rx_bytes,
        .frames_ok = counters.frames_ok,
        .crc_errors = counters.crc_errors,
        .version_errors = counters.version_errors,
        .cmd_dropped = counters.cmd_dropped,
        .ack_send_fail = s_ack_send_fail,
    };
    uint8_t payload[PROTOCOL_STATUS_PAYLOAD_SIZE];
    size_t size = protocol_status_encode(&status, payload, sizeof(payload));
    if (size)
        (void)telemetry_send_control(PROTOCOL_STATUS, payload, (uint16_t)size);
}

static void send_start_ack(uint32_t session_id, uint8_t status, uint8_t config_len)
{
    // "<project>/<version>", e.g. "wisentry_collector/7551e61-dirty": the collector records
    // which firmware project produced a capture, not only its commit.
    const esp_app_desc_t *description = esp_app_get_description(); // Application image description.
    char firmware_id[80];                         // Both fields are char[32]: at most 63 characters.
    int written = description                     // Characters formatted (negative on error).
        ? snprintf(firmware_id, sizeof(firmware_id), "%s/%s", description->project_name, description->version)
        : snprintf(firmware_id, sizeof(firmware_id), "unknown");
    size_t firmware_len = written < 0 ? 0 : strnlen(firmware_id, 64); // The wire field holds 64 bytes.
    uint8_t payload[16 + 64];
    put_u32(payload, session_id);
    payload[4] = status;
    payload[5] = PROTOCOL_VERSION;
    payload[6] = (uint8_t)firmware_len;
    put_u64(payload + 7, (uint64_t)esp_timer_get_time());
    memcpy(payload + 15, firmware_id, firmware_len);
    payload[15 + firmware_len] = config_len;
    for (unsigned attempt = 0; attempt < 2; ++attempt) {
        if (telemetry_send_control(PROTOCOL_START_ACK, payload, (uint16_t)(16 + firmware_len)))
            return;
        protocol_counter_add_sat(&s_ack_send_fail, 1);
    }
}

static void stop_session(struct telemetry_context *ctx, uint8_t reason)
{
    session_transition_t transition = session_fsm_transition(
        s_session_running ? SESSION_RUNNING : SESSION_IDLE,
        reason == STATUS_REASON_HOST_STOP ? SESSION_EVENT_STOP : reason == STATUS_REASON_WIFI_LOST ? SESSION_EVENT_WIFI_LOST
                                                                                                   : SESSION_EVENT_HEARTBEAT_TIMEOUT);
    if ((transition.actions & SESSION_ACTION_STOP) == 0)
        return;
    ++s_session_epoch;
    telemetry_set_session_running(false);
    traffic_generator_pause_counting();
    csi_capture_pause();
    uint8_t slot;
    while (xQueueReceive(ctx->queue, &slot, 0) == pdTRUE)
        csi_capture_release(slot);
    // A real stop keeps capture on for the detector; start_session (reason NONE) resumes it itself.
    if (s_capture_always_on && reason != STATUS_REASON_NONE)
        csi_capture_resume();
    s_pending_reason = reason;
}

static void start_session(struct telemetry_context *ctx, const telemetry_control_t *command)
{
    if (command->length < 7)
    {
        send_start_ack(0, START_BAD_CONFIG, 0);
        return;
    }
    uint32_t session_id = get_u32(command->payload);
    uint16_t heartbeat_ms = get_u16(command->payload + 4);
    uint8_t config_len = command->payload[6];
    if (command->length != (uint16_t)(7 + config_len) || config_len > CONFIG_CSI_SESSION_MAX_CONFIG || heartbeat_ms < CONFIG_CSI_SESSION_HEARTBEAT_MIN_MS)
    {
        send_start_ack(session_id, START_BAD_CONFIG, 0);
        return;
    }
    if (!s_session_ready || !wifi_connection_is_connected())
    {
        (void)session_fsm_transition(s_session_running ? SESSION_RUNNING : SESSION_IDLE,
                                     SESSION_EVENT_START_NOT_READY);
        send_start_ack(session_id, START_NOT_READY, config_len);
        return;
    }
    session_transition_t transition = session_fsm_transition(
        s_session_running ? SESSION_RUNNING : SESSION_IDLE, SESSION_EVENT_START_READY);
    if ((transition.actions & SESSION_ACTION_START) == 0)
    {
        send_start_ack(session_id, START_BUSY, config_len);
        return;
    }
    if (s_session_running && session_id == s_session_id && heartbeat_ms == s_heartbeat_timeout_ms &&
        config_len == s_session_config_len && memcmp(command->payload + 7, s_session_config, config_len) == 0)
    {
        if (transition.actions & SESSION_ACTION_RENEW_WATCHDOG)
            s_last_heartbeat_us = (uint64_t)esp_timer_get_time();
        send_start_ack(session_id, START_OK, config_len);
        return;
    }
    if (s_session_running && session_id == s_session_id)
    {
        send_start_ack(session_id, START_BAD_CONFIG, config_len);
        return;
    }
    stop_session(ctx, STATUS_REASON_NONE);
    ++s_session_epoch;
    traffic_generator_pause_counting();
    // Capture may be running for the detector even while IDLE: stop it and drop queued slots
    // before resetting the counters, so the session starts from sequence 0.
    csi_capture_pause();
    uint8_t slot;
    while (xQueueReceive(ctx->queue, &slot, 0) == pdTRUE)
        csi_capture_release(slot);
    csi_capture_reset_session();
    traffic_generator_reset_stats();
    diagnostics_reset_csi_histograms();
    telemetry_reset_tx_drops();
    s_session_id = session_id;
    s_heartbeat_timeout_ms = heartbeat_ms;
    s_session_config_len = config_len;
    memcpy(s_session_config, command->payload + 7, config_len);
    if (transition.actions & SESSION_ACTION_RENEW_WATCHDOG)
        s_last_heartbeat_us = (uint64_t)esp_timer_get_time();
    send_start_ack(session_id, START_OK, config_len);
    telemetry_set_session_running(true);
    csi_capture_resume();
    traffic_generator_resume_counting();
}

static void handle_control(struct telemetry_context *ctx, const telemetry_control_t *command)
{
    if (command->type == PROTOCOL_START)
    {
        start_session(ctx, command);
        return;
    }
    if (command->type == PROTOCOL_PROVISION && s_provision_handler)
    {
        static uint8_t response[TELEMETRY_PROVISION_RESPONSE_MAX]; // Only this task answers requests.
        size_t length = s_provision_handler(command->payload, command->length, response, sizeof(response));
        if (length)
            (void)telemetry_send_control(PROTOCOL_PROVISION_RESULT, response, (uint16_t)length);
        return;
    }
    if (command->type == PROTOCOL_HEARTBEAT && command->length == 4)
    {
        session_state_t state = s_session_running ? SESSION_RUNNING : SESSION_IDLE;
        session_event_t event = state == SESSION_RUNNING && get_u32(command->payload) == s_session_id
                                    ? SESSION_EVENT_HEARTBEAT_MATCH
                                    : SESSION_EVENT_HEARTBEAT_OTHER;
        session_transition_t transition = session_fsm_transition(state, event);
        if (transition.actions & SESSION_ACTION_RENEW_WATCHDOG)
            s_last_heartbeat_us = (uint64_t)esp_timer_get_time();
        if (transition.actions & SESSION_ACTION_RESPOND_STATUS)
        {
            send_status(s_pending_reason);
            s_pending_reason = STATUS_REASON_NONE;
        }
        return;
    }
    if (command->type == PROTOCOL_STOP && command->length == 4 && s_session_running &&
        get_u32(command->payload) == s_session_id)
    {
        stop_session(ctx, STATUS_REASON_HOST_STOP);
        send_status(s_pending_reason);
        s_pending_reason = STATUS_REASON_NONE;
    }
}

// Redirect logs from arbitrary task contexts. Keep this path zero-wait: taking
// the one-tick data timeout here could block a non-telemetry task for 10 ms.
// ESP-IDF logging is task-context only; this callback is not an ISR transport.
static int telemetry_vprintf(const char *fmt, va_list args)
{
    char line[TELEMETRY_LOG_LINE_SIZE];                    // Temporary formatted log line.
    int needed = vsnprintf(line, sizeof(line), fmt, args); // Required formatted length.
    size_t length = needed < 0 ? 0 : (size_t)needed;       // Bytes available to frame.
    if (length >= sizeof(line))
        length = sizeof(line) - 1;
    size_t offset = 0; // Current offset while splitting a log line.
    while (offset < length)
    {
        uint16_t n = (uint16_t)((length - offset) > PROTOCOL_MAX_PAYLOAD ? PROTOCOL_MAX_PAYLOAD : length - offset);
        send_frame(PROTOCOL_LOG, (const uint8_t *)line + offset, n, 0);
        offset += n;
    }
    return needed;
}

// Consume CSI slots and periodically publish CSI and diagnostic frames.
static void telemetry_task(void *arg)
{
    struct telemetry_context *ctx = arg;                                             // Queue and diagnostics callback configuration.
    uint8_t slot;                                                                    // CSI pool slot received from the queue.
    uint8_t payload[PROTOCOL_MAX_PAYLOAD];                                           // Reused payload buffer for all frame types.
    int64_t next = esp_timer_get_time() + (int64_t)TELEMETRY_STATS_PERIOD_MS * 1000; // Next STAT time.
    static telemetry_control_t command; // ~1 KB; static to keep it off the task stack (single telemetry task).
    for (;;)
    {
        if (s_command_queue && xQueueReceive(s_command_queue, &command, 0) == pdTRUE)
            handle_control(ctx, &command);
        TickType_t wait = pdMS_TO_TICKS(10); // Keep the task responsive to STAT deadlines.
        if (xQueueReceive(ctx->queue, &slot, wait) == pdTRUE)
        {
            const csi_packet_t *p = csi_capture_packet(slot); // Packet referenced by the slot.
            if (s_frame_observer)
                s_frame_observer(p);                          // Copies the frame; never blocks.
            if (s_session_running && p && p->len <= CSI_SLOT_PAYLOAD_MAX)
            {
                payload[0] = (uint8_t)p->sequence;
                payload[1] = (uint8_t)(p->sequence >> 8);
                payload[2] = (uint8_t)(p->sequence >> 16);
                payload[3] = (uint8_t)(p->sequence >> 24);
                for (unsigned i = 0; i < 8; i++)
                    payload[4 + i] = (uint8_t)(p->timestamp_us >> (8 * i));
                payload[12] = p->channel;
                payload[13] = (uint8_t)p->rssi;
                payload[14] = (uint8_t)p->len;
                payload[15] = (uint8_t)(p->len >> 8);
                memcpy(payload + 16, p->csi_data, p->len);
                send_frame(PROTOCOL_CSI, payload, (uint16_t)(16 + p->len), TELEMETRY_TX_TIMEOUT_TICKS);
            }
            csi_capture_release(slot);
        }
        int64_t now = esp_timer_get_time(); // Current time used for STAT scheduling.
        if (s_session_running && ctx->formatter && now >= next)
        {
            uint32_t stat[14];
            for (unsigned i = 0; i < 14; i++)
                stat[i] = 0;
            ctx->formatter(stat, s_tx_drops);
            for (unsigned i = 0; i < 14; i++)
                for (unsigned b = 0; b < 4; b++)
                    payload[i * 4 + b] = (uint8_t)(stat[i] >> (8 * b));
            send_frame(PROTOCOL_STAT, payload, 56, TELEMETRY_TX_TIMEOUT_TICKS);
#if CSI_FRAME_DIAGNOSTICS
            diagnostics_log_csi_histograms();
#endif
            next = now + (int64_t)TELEMETRY_STATS_PERIOD_MS * 1000;
        }
        if (s_session_running)
        {
            if (!wifi_connection_is_connected())
            {
                stop_session(ctx, STATUS_REASON_WIFI_LOST);
            }
            else if (s_last_heartbeat_us && (uint64_t)now - s_last_heartbeat_us >= (uint64_t)s_heartbeat_timeout_ms * 1000)
            {
                stop_session(ctx, STATUS_REASON_HEARTBEAT_TIMEOUT);
            }
        }
    }
}

// Install the USB driver, redirect logging, and launch the telemetry task.
esp_err_t telemetry_start(QueueHandle_t queue, telemetry_stats_formatter_t formatter)
{
    if (!queue)
        return ESP_ERR_INVALID_ARG;
    usb_serial_jtag_driver_config_t config = {
        // USB buffer sizes selected for the TX mode.
        .tx_buffer_size = TELEMETRY_INTERRUPT_TX ? 2048 : 256,
        .rx_buffer_size = CONFIG_CSI_SESSION_USB_RX_BUFFER_SIZE,
    };
    esp_err_t err = usb_serial_jtag_driver_install(&config);
    if (err != ESP_OK)
        return err; // Install USB transport.
    s_tx_mutex = xSemaphoreCreateMutex();
    if (s_tx_mutex == NULL)
        return ESP_ERR_NO_MEM;
    esp_log_set_vprintf(telemetry_vprintf);
    static struct telemetry_context ctx; // Static lifetime because the task retains its address.
    ctx.queue = queue;
    ctx.formatter = formatter;
    s_command_queue = xQueueCreate(CONFIG_CSI_SESSION_CONTROL_QUEUE_LENGTH, sizeof(telemetry_control_t));
    if (s_command_queue == NULL)
        return ESP_ERR_NO_MEM;
    host_session_start(s_command_queue);
    return xTaskCreate(telemetry_task, "telemetry", TELEMETRY_TASK_STACK_SIZE, &ctx, TELEMETRY_TASK_PRIORITY, NULL) == pdPASS ? ESP_OK : ESP_ERR_NO_MEM;
}
