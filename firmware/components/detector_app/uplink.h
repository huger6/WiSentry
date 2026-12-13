#pragma once

// Delivers fall events and heartbeats to the backend (docs/backend_api.md) from a task that
// runs below the detector. Events wait in a 16-message queue (uplink/uplink_queue.h). A
// message is written to NVS only when its first attempt fails, so normal operation does not
// wear the flash, and messages restored after a reboot keep their event ID.

#include <stdbool.h>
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

// The backend is configured and its last request (heartbeat or event) was delivered. False
// after a request without a response or with an error status, until one succeeds again.
bool uplink_backend_reachable(void);

// Called from the delivery task when the first attempt of an alarm's `detected` message was
// not delivered, so another transport can carry the alert. NULL removes it.
typedef void (*uplink_undelivered_hook_t)(uint32_t sequence, uint16_t probability_permille);
void uplink_set_undelivered_hook(uplink_undelivered_hook_t hook);

// Write the messages still waiting to NVS, so a planned restart loses none. Waits at most
// `timeout_ms` for the delivery task.
void uplink_save_pending(uint32_t timeout_ms);

// Factory reset: forget the messages still waiting, in RAM and in NVS.
void uplink_discard_pending(void);

// Why a backend check failed (docs/provisioning.md, backend_error).
typedef enum {
    UPLINK_CHECK_OK = 0,
    UPLINK_CHECK_DNS = 1,
    UPLINK_CHECK_CONNECT = 2,
    UPLINK_CHECK_TLS = 3,
    UPLINK_CHECK_TIMEOUT = 4,
    UPLINK_CHECK_HTTP_STATUS = 5,
    UPLINK_CHECK_OTHER = 6,
} uplink_check_t;

// Setup only, instead of uplink_start: send one heartbeat with state `provisioning` to the
// backend of `config` and wait for the answer. `http_status` is 0 without a response.
uplink_check_t uplink_check_backend(const device_config_t *config, int8_t rssi, uint8_t wifi_channel,
                                    uint16_t *http_status);
