# ESP32-C5 Firmware

This module contains the ESP-IDF receiver application running on the ESP32-C5.
It joins the SoftAP created by [`emitter`](./emitter/README.md), enables CSI
capture from that emitter, and sends binary telemetry over USB Serial/JTAG.
The application uses a FreeRTOS queue of static pool slot indices to connect
capture to telemetry. No external router or access point is required.

## Prerequisites

- ESP-IDF installed and configured in the environment.
- ESP32-C5 connected over USB.
- Serial port and access permissions configured.

## Build and flash

Run these commands from this directory:

```powershell
cd firmware
idf.py set-target esp32c5
idf.py build
idf.py flash
```

`set-target` is only required when configuring the project for the first time.
To build, flash, and open the monitor in one operation:

```powershell
idf.py build flash monitor
```

Close the monitor with `Ctrl+]`.

## Configuration

```powershell
idf.py menuconfig
```

The emitter SoftAP credentials and ping interval, CSI parameters,
the queue, and telemetry configuration are defined in
`main/csi_config.h`. The application is coordinated by `main/main.c`; capture
and telemetry are implemented in `main/tasks/`.

The USB stream uses the versioned CSI/STAT/LOG framing defined in
[`../docs/protocol.md`](../docs/protocol.md). `serial_collector.py` decodes the
frames and continues writing CSI samples as CSV. The timestamp source is
selected after on-device jitter measurement. Use `CONFIG_CSI_POOL_SLOTS` to
tune the static pool based on the STAT free-heap and pool exhaustion counters.
Use `CONFIG_TELEMETRY_INTERRUPT_TX` to select the buffered interrupt-driven USB
transmit path or the default busy-wait path for hardware comparison.

`CONFIG_CSI_FRAME_DIAGNOSTICS` is disabled by default. Enable it in menuconfig
to count BSSID-matched frame-control, PHY rate/format, and payload-length
histograms. The Wi-Fi callback runs around 100 times per second; this option
adds only bounded table lookups and counter increments there, with no logging,
locks, or packet copies. The three cumulative WARN lines are emitted beside
each STAT (1000 ms by default). Its fixed tables and special counters use about
232 bytes of static RAM; when disabled, the histogram code and storage are
compiled out.

`CONFIG_CSI_FILTER_FRAME_TYPE` defaults to enabled and accepts only the
`CONFIG_CSI_ACCEPTED_FRAME_KEY` (default `0x28`, type 2/subtype 8 QoS data).
The classifier runs after the emitter BSSID check and before sequence
assignment and timestamp jitter measurement. Histogram A is updated before
this filter, so rejected frame types remain visible; a missing header is
counted as `hdr_null` when diagnostics are enabled and is accepted fail-open.
`rx` still counts every driver callback before all filters. Consequently,
`rx - ping_ok` includes about 0.9 beacon/s, while the post-filter health check
is `queued - ping_ok`, which should stay near zero. The type-rejected counter
is logged only with CSI diagnostics and is not part of STAT or protocol v1.

## Cleaning

```powershell
idf.py clean
idf.py fullclean
```

Use `fullclean` when you also need to remove the `build` directory and all
generated artifacts.
