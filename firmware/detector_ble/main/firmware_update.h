#pragma once

// Installs a firmware received over BLE or USB into the application slot that is not
// running (ota_0 / ota_1). The bootloader goes back to the previous firmware if the new one
// resets before firmware_confirm_after ends.

#include <stddef.h>
#include <stdint.h>
#include "prov_protocol.h"

uint32_t firmware_update_max_size(void);      // Bytes of one application slot.
prov_status_t firmware_update_begin(void);
prov_status_t firmware_update_write(uint32_t offset, const uint8_t *data, size_t length);
// Check the image and select it for the next boot. `version` receives its version.
prov_status_t firmware_update_finish(char *version, size_t size);
void firmware_update_abort(void);

// Keep the running firmware for good, now or once it has run for `seconds`.
void firmware_confirm(void);
void firmware_confirm_after(uint32_t seconds);
