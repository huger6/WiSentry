#pragma once

// Planned restarts. The receiver restarts to enter setup, to leave it and to run a new
// firmware: BLE needs most of the free RAM, so the detector and BLE never run together.

#include <stdint.h>

// Why the next boot opens setup. Kept in NVS across the restart.
typedef enum {
    SETUP_REASON_NONE = 0,                     // Detect.
    SETUP_REASON_BUTTON = 1,                   // BOOT was held for 3 seconds.
    SETUP_REASON_USB = 2,                      // ENTER_SETUP over USB.
    SETUP_REASON_WIFI_FAILED = 3,              // The stored network did not work for a while.
    SETUP_REASON_UNCONFIGURED = 4,             // There is no network to join.
} setup_reason_t;

// Read and clear the reason stored before the restart.
setup_reason_t restart_take_reason(void);

// Save the waiting alerts, then restart after `delay_ms` (so that a response can still be
// sent). Returns at once; only the first call counts.
void restart_receiver(setup_reason_t reason, uint32_t delay_ms);
