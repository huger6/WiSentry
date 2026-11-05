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

## Cleaning

```powershell
idf.py clean
idf.py fullclean
```

Use `fullclean` when you also need to remove the `build` directory and all
generated artifacts.
