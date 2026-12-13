#pragma once

// Runs the fall detector (fall_inference/fall_detector.h) on the receiver. inference_start loads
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

// Detector state reported in heartbeats (docs/backend_api.md).
typedef struct {
    bool enabled;                             // A model is loaded and running.
    bool detecting;                           // A window ran within the last 2 s.
    bool incompatible;                        // Most CSI frames of the last period had the wrong length.
    uint16_t csi_rate_dhz;                    // Frames per second x10 over the last statistics period.
    uint8_t model_band;                       // WSM_BAND_* of the package.
    uint8_t model_wifi_channel;               // Channel the package expects (0 = any).
    const char *model_id;                     // "" without a model.
    const char *model_hash;                   // First 8 bytes of the package SHA-256, hex.
    const char *model_source;                 // default, uploaded, none.
} inference_status_t;

void inference_get_status(inference_status_t *status);
