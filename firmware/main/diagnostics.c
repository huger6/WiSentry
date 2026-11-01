#include "esp_timer.h"
#include "tasks/csi_capture.h"
#include "tasks/telemetry.h"
#include "traffic_generator.h"
#include "diagnostics.h"

// Combine CSI, traffic, transport, timing, and memory counters into the
// fixed-order payload expected by the host protocol decoder.
void diagnostics_format_stats(uint32_t out[14], uint32_t tx_drops)
{
    csi_capture_stats_t csi=csi_capture_get_stats();       // Snapshot of CSI capture counters.
    traffic_generator_stats_t traffic=traffic_generator_get_stats(); // Snapshot of ping counters.
    out[0]=(uint32_t)esp_timer_get_time(); out[1]=csi.callbacks_received;
    out[2]=csi.wrong_mac; out[3]=csi.wrong_len; out[4]=csi.queued;
    out[5]=csi.queue_full; out[6]=csi.pool_exhausted; out[7]=traffic.replies;
    out[8]=traffic.timeouts; out[9]=tx_drops;
    out[10]=csi.timestamp_source; out[11]=csi.timer_jitter_us; out[12]=csi.rx_jitter_us;
    out[13]=csi.heap_free_start;
}
