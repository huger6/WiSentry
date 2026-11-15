#include "host_session.h"
#include "protocol_codec.h"
#include "tasks/telemetry.h"
#include "csi_config.h"
#include "driver/usb_serial_jtag.h"
#include "freertos/FreeRTOS.h"
#include "freertos/portmacro.h"
#include "freertos/task.h"
#include <string.h>

static QueueHandle_t s_commands;
static portMUX_TYPE s_drop_mux = portMUX_INITIALIZER_UNLOCKED;
static uint32_t s_dropped_commands;

static void dispatch_frame(const protocol_frame_t *frame, void *context)
{
    QueueHandle_t queue = context;
    telemetry_control_t command = { .type = frame->type, .length = frame->length };
    if (frame->length) memcpy(command.payload, frame->payload, frame->length);
    if (xQueueSend(queue, &command, 0) != pdTRUE) {
        portENTER_CRITICAL(&s_drop_mux);
        ++s_dropped_commands;
        portEXIT_CRITICAL(&s_drop_mux);
    }
}

static void host_session_task(void *argument)
{
    QueueHandle_t queue = argument;
    protocol_decoder_t decoder;
    protocol_decoder_init(&decoder);
    uint8_t bytes[CONFIG_CSI_SESSION_USB_RX_BUFFER_SIZE];
    for (;;) {
        int count = usb_serial_jtag_read_bytes((char *)bytes, sizeof(bytes), pdMS_TO_TICKS(CONFIG_CSI_SESSION_POLL_INTERVAL_MS));
        if (count > 0) (void)protocol_decoder_feed(&decoder, bytes, (size_t)count, dispatch_frame, queue);
    }
}

void host_session_start(QueueHandle_t command_queue)
{
    s_commands = command_queue;
    configASSERT(s_commands != NULL);
    BaseType_t result = xTaskCreate(host_session_task, "host_session",
        CONFIG_CSI_SESSION_TASK_STACK_SIZE, s_commands, CONFIG_CSI_SESSION_TASK_PRIORITY, NULL);
    configASSERT(result == pdPASS);
}

uint32_t host_session_dropped_commands(void)
{
    uint32_t value;
    portENTER_CRITICAL(&s_drop_mux);
    value = s_dropped_commands;
    portEXIT_CRITICAL(&s_drop_mux);
    return value;
}
