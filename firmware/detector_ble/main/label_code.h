#pragma once

// The secret code printed on the device label: 24 hexadecimal characters that prove that
// whoever connects over BLE can see the device. Created once from the hardware random
// generator and kept in NVS. A factory reset keeps it, so the label stays valid.

#include "esp_err.h"

// Load the code, or create it. Call after Wi-Fi started: its radio feeds the generator.
esp_err_t label_code_init(void);

// The code, or "" before label_code_init.
const char *label_code_get(void);

// Write the code to the USB console, to prepare the label.
void label_code_print(void);
