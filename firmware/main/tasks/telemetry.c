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

struct telemetry_context {
    QueueHandle_t queue;                       // Queue containing captured CSI slot indices.
    telemetry_stats_formatter_t formatter;     // Optional callback that fills STAT fields.
};
static volatile uint32_t s_tx_drops;           // Frames that could not be fully written to USB.
static SemaphoreHandle_t s_tx_mutex;           // Serializes CSI, STAT, and LOG frame writes.

// Encode and write one protocol frame, recording transport backpressure as a
// drop so it remains visible in subsequent STAT frames.
static bool send_frame(protocol_type_t type, const uint8_t *payload, uint16_t len,
                       TickType_t timeout_ticks)
{
    uint8_t frame[PROTOCOL_FRAME_OVERHEAD + PROTOCOL_MAX_PAYLOAD]; // Encoded frame buffer.
    size_t size = protocol_encode(type, payload, len, frame, sizeof(frame)); // Encoded size.
    if (!size || s_tx_mutex == NULL ||
        xSemaphoreTake(s_tx_mutex, timeout_ticks) != pdTRUE)
    {
        ++s_tx_drops;
        return false;
    }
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

// Redirect logs from arbitrary task contexts. Keep this path zero-wait: taking
// the one-tick data timeout here could block a non-telemetry task for 10 ms.
// ESP-IDF logging is task-context only; this callback is not an ISR transport.
static int telemetry_vprintf(const char *fmt, va_list args)
{
    char line[TELEMETRY_LOG_LINE_SIZE];         // Temporary formatted log line.
    int needed = vsnprintf(line, sizeof(line), fmt, args); // Required formatted length.
    size_t length = needed < 0 ? 0 : (size_t)needed;       // Bytes available to frame.
    if (length >= sizeof(line)) length = sizeof(line) - 1;
    size_t offset = 0;                          // Current offset while splitting a log line.
    while (offset < length) { uint16_t n = (uint16_t)((length-offset) > PROTOCOL_MAX_PAYLOAD ? PROTOCOL_MAX_PAYLOAD : length-offset); send_frame(PROTOCOL_LOG,(const uint8_t *)line+offset,n,0); offset += n; }
    return needed;
}

// Consume CSI slots and periodically publish CSI and diagnostic frames.
static void telemetry_task(void *arg)
{
    struct telemetry_context *ctx = arg;        // Queue and diagnostics callback configuration.
    uint8_t slot;                               // CSI pool slot received from the queue.
    uint8_t payload[PROTOCOL_MAX_PAYLOAD];      // Reused payload buffer for all frame types.
    int64_t next = esp_timer_get_time() + (int64_t)TELEMETRY_STATS_PERIOD_MS*1000; // Next STAT time.
    for (;;) {
        TickType_t wait = pdMS_TO_TICKS(10);    // Keep the task responsive to STAT deadlines.
        if (xQueueReceive(ctx->queue, &slot, wait) == pdTRUE) {
            const csi_packet_t *p = csi_capture_packet(slot); // Packet referenced by the slot.
            if (p && p->len <= CSI_SLOT_PAYLOAD_MAX) {
                payload[0]=(uint8_t)p->sequence; payload[1]=(uint8_t)(p->sequence>>8); payload[2]=(uint8_t)(p->sequence>>16); payload[3]=(uint8_t)(p->sequence>>24);
                for (unsigned i=0;i<8;i++) payload[4+i]=(uint8_t)(p->timestamp_us>>(8*i));
                payload[12]=p->channel; payload[13]=(uint8_t)p->rssi; payload[14]=(uint8_t)p->len; payload[15]=(uint8_t)(p->len>>8);
                memcpy(payload+16,p->csi_data,p->len); send_frame(PROTOCOL_CSI,payload,(uint16_t)(16+p->len),TELEMETRY_TX_TIMEOUT_TICKS);
            }
            csi_capture_release(slot);
        }
        int64_t now=esp_timer_get_time();         // Current time used for STAT scheduling.
        if(ctx->formatter && now>=next) {
            uint32_t stat[14];
            for(unsigned i=0;i<14;i++)stat[i]=0;
            ctx->formatter(stat,s_tx_drops);
            for(unsigned i=0;i<14;i++)for(unsigned b=0;b<4;b++)payload[i*4+b]=(uint8_t)(stat[i]>>(8*b));
            send_frame(PROTOCOL_STAT,payload,56,TELEMETRY_TX_TIMEOUT_TICKS);
#if CSI_FRAME_DIAGNOSTICS
            diagnostics_log_csi_histograms();
#endif
            next=now+(int64_t)TELEMETRY_STATS_PERIOD_MS*1000;
        }
    }
}

// Install the USB driver, redirect logging, and launch the telemetry task.
esp_err_t telemetry_start(QueueHandle_t queue, telemetry_stats_formatter_t formatter)
{
    if (!queue) return ESP_ERR_INVALID_ARG;
    usb_serial_jtag_driver_config_t config={    // USB buffer sizes selected for the TX mode.
        .tx_buffer_size=TELEMETRY_INTERRUPT_TX ? 2048 : 256,
        .rx_buffer_size=256,
    };
    esp_err_t err=usb_serial_jtag_driver_install(&config); if(err!=ESP_OK)return err; // Install USB transport.
    s_tx_mutex = xSemaphoreCreateMutex();
    if (s_tx_mutex == NULL)
        return ESP_ERR_NO_MEM;
    esp_log_set_vprintf(telemetry_vprintf);
    static struct telemetry_context ctx;        // Static lifetime because the task retains its address.
    ctx.queue=queue; ctx.formatter=formatter;
    return xTaskCreate(telemetry_task,"telemetry",TELEMETRY_TASK_STACK_SIZE,&ctx,TELEMETRY_TASK_PRIORITY,NULL)==pdPASS?ESP_OK:ESP_ERR_NO_MEM;
}
