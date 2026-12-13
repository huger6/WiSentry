#pragma once

// Routes detector events to the existing Wi-Fi/API uplink. A fall alarm also goes out as a
// compact LoRaWAN uplink when the API cannot take it: Wi-Fi is disconnected, the backend's last
// request failed, or the alarm's first delivery attempt fails. The detector never waits for
// the radio, and a missing or broken radio only affects LoRa.

#include <stdint.h>
#include "esp_err.h"
#include "config_store.h"
#include "uplink/uplink_messages.h"

// Start the API path and the optional LoRa path. Missing LoRa credentials do not disable API.
esp_err_t alert_transport_start(const device_config_t *config);

// A new alarm. Returns the backend event sequence for alert_report_assessed, or 0 when no
// backend is configured.
uint32_t alert_report_detected(uint16_t probability_permille, int64_t detected_us);

// The severity of the alarm `sequence` returned by alert_report_detected.
void alert_report_assessed(uint32_t sequence, int64_t detected_us, uint16_t probability_permille,
                           uplink_severity_t severity);

// Wi-Fi obtained an IP address. Runs in the event task.
void alert_notify_link_up(void);
