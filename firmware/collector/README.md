# Collector firmware

This is the capture-only receiver. Datasets are recorded with the
[detector](../detector/README.md), which streams the same CSI while its model runs. It joins the [emitter](../emitter/README.md)'s
SoftAP, pings it every 10 ms and captures the CSI of the replies. During a session it
streams the CSI, STAT and LOG frames to `serial_collector.py` over USB Serial/JTAG
([protocol](../../docs/protocol.md)). It runs no model and makes no connection to the
backend.

`main/main.c` only starts the services: USB telemetry, Wi-Fi, CSI capture and the pings.
All the receiver code is in the shared
[`components/csi_receiver`](../README.md#shared-receiver-configuration) component.
Capture runs only between the collector's START and STOP.

## Build and flash

```powershell
cd firmware\collector
idf.py build
idf.py flash monitor
```

Flash and start the emitter first. Stop `serial_collector.py` before flashing, because it
holds the COM port.

## Configuration

- **Settings.** `idf.py menuconfig`, under **CSI capture configuration**; see
  [shared receiver configuration](../README.md#shared-receiver-configuration). Commit
  `sdkconfig` together with the build you flash. `serial_collector.py` reads the declared
  values (ping interval, timeouts) from this file, and its declared-vs-measured warnings are
  only right when the file matches the board.
- **Flash and partitions.** 4 MB flash and the default single-app partition table. The
  collector needs no model partition.

## Checking the firmware

At the start of every capture, `serial_collector.py` prints the receiver's firmware ID.
With this firmware it reads `wisentry_collector/<version>`; with the detector,
`wisentry_detector/<version>`
([which firmware is on the board?](../README.md#which-firmware-is-on-the-board)).
