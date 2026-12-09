#pragma once

// Routes the detector's messages to the transport chosen in WISENTRY_ALERT_TRANSPORT:
// - Wi-Fi: the backend uplink (uplink.h), unchanged;
// - LoRa: 5-byte LoRaWAN uplinks (lora_manager.h, lora_payload.h). The backend uplink does
//   not start; heartbeats go out at boot, at the first Wi-Fi connection and every
//   WISENTRY_LORA_HEARTBEAT_INTERVAL_MIN.
// Wi-Fi itself stays on with either transport: it carries the CSI.

#include <stdint.h>
#include "esp_err.h"
#include "config_store.h"
#include "uplink/uplink_messages.h"

// Start the chosen transport. With LoRa, missing credentials are logged and alarms are only
// logged too: the detector keeps running.
esp_err_t alert_transport_start(const device_config_t *config);

// A new alarm. Returns the event's sequence number for alert_report_assessed, or 0 when it
// cannot be sent (Wi-Fi transport without a configured backend).
uint32_t alert_report_detected(uint16_t probability_permille, int64_t detected_us);

// The severity of the alarm `sequence` returned by alert_report_detected.
void alert_report_assessed(uint32_t sequence, int64_t detected_us, uint16_t probability_permille,
                           uplink_severity_t severity);

// Wi-Fi obtained an IP address. Runs in the event task.
void alert_notify_link_up(void);
