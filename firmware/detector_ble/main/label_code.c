#include "label_code.h"

#include <stdio.h>
#include <string.h>
#include "driver/usb_serial_jtag.h"
#include "esp_random.h"
#include "freertos/FreeRTOS.h"
#include "nvs.h"
#include "config_store.h"
#include "prov_protocol.h"

#define KEY_LABEL "label_code"                // NVS key.

static char s_code[PROV_LABEL_CODE_LENGTH + 1]; // The code, or "".

esp_err_t label_code_init(void)
{
    nvs_handle_t handle;                      // Read-write handle.
    esp_err_t err = nvs_open(CONFIG_STORE_NAMESPACE, NVS_READWRITE, &handle);
    if (err != ESP_OK)
        return err;
    char code[PROV_LABEL_CODE_LENGTH + 1] = ""; // Published in s_code only when it is stored.
    size_t size = sizeof(code);               // In: buffer size; out: bytes with the NUL.
    err = nvs_get_str(handle, KEY_LABEL, code, &size);
    if (err != ESP_OK || strlen(code) != PROV_LABEL_CODE_LENGTH) {
        uint8_t random[PROV_LABEL_CODE_LENGTH / 2]; // 96 random bits.
        esp_fill_random(random, sizeof(random));
        for (size_t i = 0; i < sizeof(random); ++i)
            snprintf(code + 2 * i, 3, "%02x", random[i]);
        err = nvs_set_str(handle, KEY_LABEL, code);
        if (err == ESP_OK)
            err = nvs_commit(handle);
    }
    nvs_close(handle);
    if (err == ESP_OK)                        // Never use a code that will not survive a restart.
        memcpy(s_code, code, sizeof(s_code));
    return err;
}

const char *label_code_get(void) { return s_code; }

void label_code_print(void)
{
    char line[96];                            // Device and code, on a line of their own.
    int length = snprintf(line, sizeof(line), "\r\nLABEL CODE of %s: %s\r\n", config_store_device_id(),
                          s_code[0] ? s_code : "not ready, try again");
    // With the USB driver installed, the normal console may be redirected into frames.
    if (usb_serial_jtag_is_driver_installed())
        (void)usb_serial_jtag_write_bytes(line, (size_t)length, pdMS_TO_TICKS(100));
    else
        fputs(line, stdout);
}
