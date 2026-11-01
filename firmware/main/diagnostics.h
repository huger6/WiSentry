#pragma once

// Collect the firmware counters that are serialized into a STAT frame.

#include <stddef.h>
#include "esp_err.h"
#include "tasks/telemetry.h"

// Write the protocol-defined fourteen-field statistics payload.
void diagnostics_format_stats(uint32_t fields[14], uint32_t tx_drops); // Output fields and transport drops.
