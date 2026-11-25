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

## Board and partitions

The receiver and the emitter run on the DFRobot FireBeetle 2 ESP32-C5 (DFR1222,
[wiki](https://wiki.dfrobot.com/dfr1222/)): 4 MB flash, no PSRAM, onboard LED on
GPIO15, BOOT button on GPIO28. The chip has no floating-point unit, which shapes the
on-device inference ([model package](../docs/model_package.md)).

The receiver uses the custom table in [`partitions.csv`](partitions.csv):

| Partition | Size | Use |
|---|---:|---|
| `nvs` | 24 KB | Wi-Fi driver data; later, the provisioned configuration and the boot counter |
| `otadata`, `ota_0`, `ota_1` | 8 KB, 2 × 1792 KB | `idf.py flash` writes the application to `ota_0`; `ota_1` is reserved for future updates over the air |
| `model` | 256 KB | The model package uploaded through [provisioning](../docs/provisioning.md), if any; otherwise the default package embedded in the application runs |
| `coredump` | 64 KB | Reserved for `CONFIG_ESP_COREDUMP_ENABLE_TO_FLASH` |

After switching from the old single-app layout, run a full `idf.py flash`, so the
bootloader, the partition table and the application are all rewritten.

## Fall detection

The receiver runs the fall detector itself (`main/inference/`, pure C), on every CSI frame:

- **Model.** A model package (`docs/model_package.md`) holds the signal processing, the
  int8/int16 network and the alarm rule. The default package is built in from
  `main/model/default_model.wsm`. An uploaded package in the `model` partition replaces it
  when it validates.
- **Tasks.** The telemetry task copies each frame to the detector task (priority 3, below
  telemetry). CSI capture stays on without a USB session; a collector session still
  records everything as before.
- **Output.** Alarms, severities and statistics go to the log, so they show up in the
  collector's `.log` file. [`docs/firmware-validation.md`](../docs/firmware-validation.md)
  lists the log lines and the measurements still pending.
- **Configuration.** Options are under **WiSentry fall detection** in menuconfig. Turning
  `WISENTRY_INFERENCE_ENABLE` off restores the capture-only behaviour.
- **Production build.** Turn `WISENTRY_USB_COLLECTOR` off (under **CSI capture
  configuration**) for a receiver that only detects:
  - the USB protocol, the telemetry and host-session tasks and their buffers are left out;
  - the detector drains the capture queue itself, without copying frames;
  - logs go to the plain console.

  The option can only be turned off while `WISENTRY_INFERENCE_ENABLE` is on. Such a build
  cannot record datasets: `serial_collector.py` gets no answer to START.
- **Changing the default model:**

  ```powershell
  python -m ml_pipeline.training.export build <run_id> --output firmware\main\model\default_model.wsm
  ```

  Add `--float-reference` to let the boot benchmark also time the float engine.

The inference sources are compiled with `-O2` even in debug builds. The host tests compile
the same files with clang, gcc or MSVC and compare them with the training code.

## Alerts to the backend

Each alarm is sent to the backend twice ([contract](../docs/backend_api.md)): `detected`
at once, then `assessed` with the severity about 20 s later. A heartbeat goes out every
5 minutes and after every Wi-Fi connection.

- **Delivery** (`uplink.c`):
  - runs in a task at priority 2, below the detector, so TLS handshakes never delay
    detection;
  - waiting messages sit in a 16-message queue;
  - a message goes to NVS only when its first attempt fails;
  - retries follow the contract (backoff, `Retry-After`, 15 minutes after 401/403).
- **Configuration** (`config_store.c`). The Wi-Fi credentials, backend URL, device token
  and room come from NVS once the receiver is provisioned. Until then, each falls back
  to Kconfig:
  - Wi-Fi: **CSI capture configuration**;
  - backend: **WiSentry backend** (`WISENTRY_DEV_BACKEND_URL`, `WISENTRY_DEV_DEVICE_TOKEN`,
    `WISENTRY_DEV_ROOM_ID`, `WISENTRY_DEV_ROOM_NAME`).

  With no valid backend, alarms are only logged.
- **Wi-Fi.** The receiver joins only 5 GHz networks when the model needs it, keeps
  reconnecting without rebooting, and follows a new BSSID or gateway after a
  reconnection.

**Testing without the real backend:**
1. Start the mock on the PC:
   `python tools\mock_backend.py --token dev-token-0123456789 --port 8080`.
2. Put the emitter in router mode, on the same network as the PC
   ([emitter README](emitter/README.md#router-mode-alerts-over-the-internet)).
3. On the receiver, set `WISENTRY_DEV_BACKEND_URL=http://<PC IP>:8080`, the same token,
   and `WISENTRY_ALLOW_HTTP=y`.

The mock prints every event and heartbeat, plus the push it would send to the app.
`--fail 503 --fail-count 3 --retry-after 5` exercises the retries.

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
