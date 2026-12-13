#pragma once

// Delivers fall events and heartbeats to the backend (docs/backend_api.md) from a task that
// runs below the detector. Events wait in a 16-message queue (uplink/uplink_queue.h). A
// message is written to NVS only when its first attempt fails, so normal operation does not
// wear the flash, and messages restored after a reboot keep their event ID.

#include <stdint.h>
#include "esp_err.h"
#include "config_store.h"
#include "uplink/uplink_messages.h"

// Start delivering with `config` (copied). Without a valid backend URL and token, alarms
// are only logged.
esp_err_t uplink_start(const device_config_t *config);

// Queue the `detected` message of a new alarm. `detected_us` is the esp_timer time of the
// detection. Returns the event's sequence number, or 0 when the backend is not configured.
uint32_t uplink_report_detected(uint16_t probability_permille, int64_t detected_us);

// Queue the `assessed` message of the alarm `sequence` returned by uplink_report_detected.
void uplink_report_assessed(uint32_t sequence, int64_t detected_us, uint16_t probability_permille,
                            uplink_severity_t severity);

// Wi-Fi obtained an IP address: send a heartbeat and retry waiting messages now.
void uplink_notify_link_up(void);
