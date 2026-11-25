#pragma once

// Runs the fall detector (inference/fall_detector.h) on the receiver. inference_start loads
// the model package, allocates the detector's arena once and starts a task below the
// telemetry priority; the telemetry task hands every CSI frame over with inference_feed.
// Alarms, severities and periodic statistics are logged (USB LOG frames during a collector
// session).

#include <stdbool.h>
#include "esp_err.h"
#include "tasks/csi_packet.h"

// Returns ESP_OK also when no usable model exists; detection then stays off.
esp_err_t inference_start(void);

// True when a model is loaded and the detector runs (CSI capture must then stay on).
bool inference_enabled(void);

// Copy one CSI frame to the inference queue. Called from the telemetry task; never blocks.
void inference_feed(const csi_packet_t *packet);
