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

The figures in the example lines are placeholders. `busy` is the share of wall time spent
processing frames. The float benchmark only runs when the package carries float reference
weights (`--float-reference`).

### First board measurement (2026-11-25)

Board and setup:
- FireBeetle 2 ESP32-C5 at 240 MHz.
- Model `20261122_191737_cnn_gru_capture_6957fa`, exported with float reference weights.
- A 3-minute collector session (`dataset/raw/random/test235_…`).
- Firmware as of the first integration, with the dot product not yet unrolled.

| Measurement | Field | Measured | Note |
|---|---|---|---|
| Integer window (GRU over 100 steps) | `bench … int=` | 47.6 ms min, 47.9 ms mean | About 10 cycles per multiply-accumulate; the estimate was 4–6 |
| Float window | `bench … float=` | 810 ms min, 815 ms mean | 17× the integer window, 3.4× the 240 ms hop |
| Front end per sample | `sample int=` / `float=` | 214 µs / 2078 µs | |
| Signal path plus front end per frame | `busy` with almost no windows | about 1.4 ms (15 % CPU) | Float math emulated in software: amplitudes, Hampel, band-pass, energy |
| Free heap | `heap`, `min` | 115 KB, minimum 93 KB | Detector arena 29.6 KB |
| Frames lost before the detector | `dropped`, `capture_lost` | 0, 0 | |
| CSI frames of another length | `rejected` | 0 | |

**Float inference cannot run in real time.** The windows alone would need 3.4× the CPU,
and the float front end (2.08 ms × 100 frames/s) another 2×. The integer engine needs
about 20 % of the CPU for windows every 240 ms, plus the signal path.

**Bug found in this run: the ping task was starved.**
- *Symptom.* `breaks` grew by one every ~5.2 s, and only ~2 windows ran every 10 s instead
  of ~41.
- *Evidence.* The capture itself had a 52 ms timestamp gap every 5.19 s, with no sequence
  gaps, which means pings were never sent rather than frames lost.
- *Cause.* ESP-IDF's ping task runs at priority 2, below the detector (3). A ~48 ms GRU
  window delayed the next pings, and the resulting CSI gap exceeded the 50 ms segment
  threshold.
- *Loop.* Every break restarted the detector's 5.1 s warm-up, and the first window of the
  next segment caused the next gap.
- *Fix.* The ping task now runs at `CONFIG_PING_TASK_PRIORITY` (default 6). A build-time
  check keeps it above the detector.
- *Impact on data.* Captures recorded with the unfixed firmware carry these gaps and should
  not be used for training.

Still to measure after the fix:
- the steady-state `busy` with a window every 240 ms;
- the integer window with the unrolled dot product.
