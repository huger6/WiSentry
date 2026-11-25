#pragma once

// Runs the fall detector (inference/fall_detector.h) on the receiver. inference_start loads
// the model package, allocates the detector's arena once and starts a task below the
// telemetry priority. Alarms, severities and periodic statistics are logged (USB LOG frames
// during a collector session, or the plain console in production builds).
//
// Frames reach the detector in one of two ways:
// - collector builds (CONFIG_WISENTRY_USB_COLLECTOR): the telemetry task drains the capture
//   queue and copies every frame with inference_feed;
// - production builds: the detector task drains the capture queue itself and releases
//   each pool slot when done, without a copy.

#include <stdbool.h>
#include "esp_err.h"
#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"
#include "tasks/csi_packet.h"

// `slot_queue` is the capture queue of pool slot indices the detector drains itself, or NULL
// when frames arrive through inference_feed. Returns ESP_OK also when no usable model exists;
// detection then stays off.
esp_err_t inference_start(QueueHandle_t slot_queue);

// True when a model is loaded and the detector runs (CSI capture must then stay on).
bool inference_enabled(void);

// Copy one CSI frame to the inference queue. Called from the telemetry task; never blocks.
void inference_feed(const csi_packet_t *packet);
