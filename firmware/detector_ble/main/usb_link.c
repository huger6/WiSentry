#include "usb_link.h"

#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "driver/usb_serial_jtag.h"
#include "driver/usb_serial_jtag_vfs.h"
#include "protocol_codec.h"
#include "setup_service.h"

#define RX_BUFFER_SIZE 4096                   // Holds several frames while flash is being erased.
#define TX_BUFFER_SIZE 2048                   // Larger than any response frame.
#define TASK_STACK 8192                       // Finishing an upload checks a whole firmware.
#define WRITE_TIMEOUT_MS 200                  // Longest wait for a full transmit buffer.

_Static_assert(PROV_MAX_REQUEST_USB <= PROTOCOL_MAX_PAYLOAD && PROV_MAX_RESPONSE <= PROTOCOL_MAX_PAYLOAD,
               "setup messages must fit one USB frame");

static void on_frame(const protocol_frame_t *frame, void *context)
{
    (void)context;
    if (frame->type != PROTOCOL_PROVISION)
        return;
    static uint8_t response[PROV_MAX_RESPONSE]; // Only this task answers requests.
    static uint8_t encoded[PROV_MAX_RESPONSE + PROTOCOL_FRAME_OVERHEAD]; // Response frame.
    size_t length = setup_service_handle_usb(frame->payload, frame->length, response, sizeof(response));
    size_t size = protocol_encode(PROTOCOL_PROVISION_RESULT, response, (uint16_t)length, encoded, sizeof(encoded));
    if (length != 0 && size != 0)
        (void)usb_serial_jtag_write_bytes(encoded, size, pdMS_TO_TICKS(WRITE_TIMEOUT_MS));
}

static void usb_link_task(void *argument)
{
    (void)argument;
    static protocol_decoder_t decoder;        // About 1 KB: kept off the stack.
    static uint8_t bytes[256];                // Received piece of the stream.
    protocol_decoder_init(&decoder);
    for (;;) {
        int count = usb_serial_jtag_read_bytes(bytes, sizeof(bytes), pdMS_TO_TICKS(100));
        if (count > 0)
            (void)protocol_decoder_feed(&decoder, bytes, (size_t)count, on_frame, NULL);
    }
}

esp_err_t usb_link_start(void)
{
    usb_serial_jtag_driver_config_t config = { .tx_buffer_size = TX_BUFFER_SIZE, .rx_buffer_size = RX_BUFFER_SIZE };
    esp_err_t err = usb_serial_jtag_driver_install(&config);
    if (err != ESP_OK)
        return err;
    usb_serial_jtag_vfs_use_driver();         // The log goes through the same buffer as the frames.
    return xTaskCreate(usb_link_task, "usb_link", TASK_STACK, NULL, 4, NULL) == pdPASS ? ESP_OK : ESP_ERR_NO_MEM;
}
