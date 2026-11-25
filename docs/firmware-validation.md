## Firmware transport and pool validation

The default build uses a 2048-byte buffered USB Serial/JTAG TX ring, which selects the driver's interrupt-driven transmit path. To compare it with the driver's default unbuffered busy-wait path, set `CONFIG_TELEMETRY_INTERRUPT_TX=n`, rebuild, and capture both modes for equal-duration runs at the same fixed ping rate. Compare STAT `tx_drops`, CSI sequence gaps, and host-observed inter-arrival times. The device is not connected in this workspace, so there are no measured driver results yet.

The static pool defaults to 16 slots. Each slot holds 1008 CSI bytes and metadata (about 16.5 KiB total for 16 slots). STAT reports free heap sampled immediately before CSI capture starts; use that value and observed pool-exhaustion counts from the target board to tune `CONFIG_CSI_POOL_SLOTS`. No target-board heap measurement was available while implementing this change, so 16 is a configurable starting capacity rather than a board-measured optimum.

The CSI timestamp source is selected by the device after 63 accepted-packet intervals. STAT reports mean absolute interval error for both clocks and which one was selected. The RX clock is extended to 64 bits starting from the `esp_timer` value at the first accepted packet, so switching to it does not move the timestamps. Firmware before this change started it at the raw 32-bit RX value, which made every capture jump at frame 63: by about −72 ms, or by about −2^32 µs (−71.6 min) once the receiver had been up for more than 71.6 min. Check that the fixed ping generator yields one accepted CSI packet per configured interval before treating the jitter comparison as representative.

## On-device fall detector

The receiver runs the detector in `firmware/main/inference/` on every CSI frame. It logs
two lines every `CONFIG_WISENTRY_INFERENCE_STATS_PERIOD_S` (10 s), plus one line per
alarm and per severity verdict. These are USB LOG frames, so they only reach the host
during a collector session, and the collector writes them to the capture's `.log` file:

```
W (…) inference: stats frames=1000 busy=7.9% push_max=31000us window=24100us | total windows=410 gated=0 alarms=0 breaks=1 rejected=0 dropped=0 oversize=0 capture_lost=0 | heap=… min=…
W (…) inference: model 20261122_191737_cnn_gru_capture_6957fa src=default hash=f2a1748d60381a25 arena=… | bench window min/avg/max int=…/…/…us float=…/…/…us | sample int=…us float=…us
W (…) inference: ALARM t_us=… p=830/1000
W (…) inference: SEVERITY alarm_t_us=… severity=recovered samples=2000
```

The figures above are placeholders. No board measurement exists yet. Still to measure on
the FireBeetle 2 ESP32-C5 at 240 MHz:

| Measurement | Field | What is expected |
|---|---|---|
| Detector CPU load | `busy` | Signal path about 10 %, plus the integer GRU (estimated 5–10 %) |
| Integer window cost | `window` (live), `bench window … int=` (min/avg/max) | Must stay well below the 240 ms hop |
| Float window cost | `bench window … float=` (min/avg/max) | Estimated 260–520 M cycles/s of work, so it should not fit in real time; this measures by how much |
| Free heap with the detector running | `heap`, `min` | Detector arena of 29.6 KB for the current model (integer engine); the float benchmark briefly adds about 17 KB at boot |
| Frames lost before the detector | `dropped` (telemetry to detector queue), `capture_lost` (capture pool or slot queue full) | 0 |
| CSI frames with another length than the package | `rejected` | 0 with the emitter on 5 GHz HT20 |

`busy` is the share of wall time spent processing frames; the detector task runs below
telemetry and above idle. The float benchmark needs a package exported with
`--float-reference`; the default package embedded for this checkpoint includes it.
