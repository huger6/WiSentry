#pragma once

#include "esp_err.h"
#include "freertos/queue.h"
#include "protocol_codec.h"
#include "tasks/csi_packet.h"
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

// Callback used to fill the fourteen 32-bit fields of a STAT payload.
typedef void (*telemetry_stats_formatter_t)(uint32_t fields[14], uint32_t tx_drops);

typedef struct { uint8_t type; uint16_t length; uint8_t payload[PROTOCOL_MAX_PAYLOAD]; } telemetry_control_t;

// Install USB Serial/JTAG transport and start the CSI telemetry task.
esp_err_t telemetry_start(QueueHandle_t csi_queue,
                          telemetry_stats_formatter_t stats_formatter); // Queue and optional STAT callback.
void telemetry_set_ready(bool ready);
// Keep CSI capture enabled outside USB sessions (on-device detection).
void telemetry_set_capture_always_on(bool always_on);
// Called by the telemetry task with every captured frame, in or out of a USB session,
// before the frame is streamed. It must copy what it needs and return at once (the
// detector's inference_feed). Set it before telemetry_start; the collector leaves it unset.
typedef void (*telemetry_frame_observer_t)(const csi_packet_t *packet);
void telemetry_set_frame_observer(telemetry_frame_observer_t observer);
// Answer setup requests (PROVISION frames, docs/provisioning.md) that arrive over USB. The
// handler runs in the telemetry task, writes at most `capacity` bytes and returns the
// response length (0 = no response). Firmware without setup leaves it unset and ignores them.
typedef size_t (*telemetry_provision_handler_t)(const uint8_t *request, size_t length,
                                                uint8_t *response, size_t capacity);
void telemetry_set_provision_handler(telemetry_provision_handler_t handler);
void telemetry_set_session_running(bool running);
bool telemetry_send_control(uint8_t type, const uint8_t *payload, uint16_t length);
void telemetry_reset_tx_drops(void);
