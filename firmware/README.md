# ESP32-C5 Firmware

This module contains the ESP-IDF application running on the ESP32-C5. It
initializes Wi-Fi, enables CSI capture, and sends packets over UART. The
application uses a FreeRTOS queue to connect the capture task to the telemetry
task.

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

CSI parameters, the queue, and telemetry configuration are defined in
`main/csi_config.h`. The application is coordinated by `main/main.c`; capture
and telemetry are implemented in `main/tasks/`.

Each UART record follows `CSI,<timestamp_us>,<channel>,<IQ...>`. The timestamp
is the ESP32 monotonic time in microseconds captured when the CSI callback
runs, so it resets when the device reboots. Rebuild and flash this firmware
before collecting data to use device timestamps instead of the legacy host
receive timestamps.

## Cleaning

```powershell
idf.py clean
idf.py fullclean
```

Use `fullclean` when you also need to remove the `build` directory and all
generated artifacts.
