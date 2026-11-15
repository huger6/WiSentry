#pragma once

// Collect the firmware counters that are serialized into a STAT frame.

#include <stddef.h>
#include <stdbool.h>
#include <stdint.h>
#include "esp_err.h"
#include "csi_config.h"
#include "tasks/telemetry.h"

// Write the protocol-defined fourteen-field statistics payload.
void diagnostics_format_stats(uint32_t fields[14], uint32_t tx_drops); // Output fields and transport drops.

#if CONFIG_CSI_FRAME_DIAGNOSTICS
// Count BSSID-matched CSI callbacks before frame-type and later filters.
// A NULL header is counted as hdr_null and is fail-open in the caller.
void diagnostics_record_csi_frame(bool hdr_valid, uint8_t type_subtype,
                                  bool retry, uint8_t rate,
                                  uint8_t cur_bb_format, uint16_t payload_len,
                                  bool payload_null, bool type_rejected);

// Emit the three cumulative histograms from task context, never from Wi-Fi RX.
void diagnostics_log_csi_histograms(void);
void diagnostics_reset_csi_histograms(void);
#else
static inline void diagnostics_reset_csi_histograms(void) {}
#endif
