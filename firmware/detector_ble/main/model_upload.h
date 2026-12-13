#pragma once

// Writes a model package received over BLE or USB into the `model` partition, replacing the
// one uploaded before. The package built into the firmware runs until the new one is
// complete and valid.

#include <stddef.h>
#include <stdint.h>
#include "prov_protocol.h"

uint32_t model_upload_max_size(void);         // Bytes of the `model` partition.
prov_status_t model_upload_begin(void);
prov_status_t model_upload_write(uint32_t offset, const uint8_t *data, size_t length);
// Check the package and select it for the next boot. `id` receives its model ID.
prov_status_t model_upload_finish(char *id, size_t size);
// Go back to the package built into the firmware.
prov_status_t model_upload_use_default(void);
