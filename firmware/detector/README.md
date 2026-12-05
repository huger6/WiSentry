# Detector firmware

This is the receiver with the on-device fall detector. [`detector_ble`](../detector_ble/README.md)
adds setup over Bluetooth and USB to it.
It captures CSI like the [collector](../collector/README.md), runs the detector on every
frame and sends alerts to the backend.

| Code | Where |
|---|---|
| Wi-Fi, pings, CSI capture, STAT diagnostics, USB collector protocol | [`components/csi_receiver`](../README.md) (shared with the collector) |
| The pure-C detector: package parser, signal path, int8/int16 network, alarm rule | `components/fall_inference` |
| Detector task, model store, configuration, alerts | `components/detector_app` (shared with `detector_ble`) |
| Start-up | `main/` |

## Build and flash

```powershell
cd firmware\detector
idf.py build
idf.py flash monitor
```

After switching from a single-app layout (the collector, or an old receiver build), run a
full `idf.py flash`. It rewrites the bootloader, the partition table and the application.

## Partitions

The detector uses the custom table in [`partitions.csv`](partitions.csv) on 4 MB flash:

| Partition | Size | Use |
|---|---:|---|
| `nvs` | 24 KB | Wi-Fi driver data, the provisioned configuration and the boot counter |
| `otadata`, `ota_0`, `ota_1` | 8 KB, 2 × 1792 KB | `idf.py flash` writes the application to `ota_0`. `ota_1` is used only by `detector_ble`, to install a new firmware. |
| `model` | 256 KB | The model package uploaded with `detector_ble`, if any. Otherwise the default package embedded in the application runs. |
| `coredump` | 64 KB | Reserved for `CONFIG_ESP_COREDUMP_ENABLE_TO_FLASH` |

## Fall detection

The detector (`components/fall_inference`, pure C) runs on every CSI frame:

- **Model.** A model package ([format](../../docs/model_package.md)) holds the signal
  processing, the int8/int16 network and the alarm rule.
  - The default package is built in from `components/detector_app/model/default_model.wsm`.
    Since 2026-12-04 it is the distilled 4-room student of run
    `20261203_211423_cnn_gru_capture_f0ad3c`, exported with `--threshold 0.6`.
  - An uploaded package in the `model` partition replaces it when it validates.
- **Tasks.** The detector task runs at priority 3, below telemetry. CSI capture stays on
  even without a USB session.
- **Output.** Alarms, severities and statistics go to the log, so they appear in the
  collector's `.log` file during a session.
  [`docs/firmware-validation.md`](../../docs/firmware-validation.md) lists the log lines
  and the measurements still pending.
- **Configuration.** The options are under **WiSentry fall detection** in menuconfig.
  Turning `WISENTRY_INFERENCE_ENABLE` off leaves capture only.
- **Changing the default model:**

  ```powershell
  python -m ml_pipeline.training.export build <run_id> --output firmware\components\detector_app\model\default_model.wsm
  ```

  Add `--float-reference` to let the boot benchmark also time the float engine.

The inference sources are compiled with `-O2` even in debug builds. The host tests compile
the same files with clang, gcc or MSVC and compare them with the training code.

## USB collector protocol and production build

`WISENTRY_USB_COLLECTOR` (under **WiSentry fall detection**) is on by default:

- In a session, `serial_collector.py` records CSI, STAT and LOG while the detector runs.
  This is how datasets are recorded (since 2026-11-26). The detector's ALARM, SEVERITY and
  statistics lines end up in the capture's `.log`.
- The telemetry task copies each frame to the detector through
  `telemetry_set_frame_observer(inference_feed)`.

Turn it off for a receiver that only detects (the production build):

- the USB protocol, the telemetry and host-session tasks and their buffers are left out;
- the detector drains the capture queue itself, without copying frames;
- logs go to the plain console.

The option can only be turned off while `WISENTRY_INFERENCE_ENABLE` is on.

## Alerts to the backend

Each alarm is sent to the backend twice ([contract](../../docs/backend_api.md)): `detected`
at once, then `assessed` with the severity about 20 s later. A heartbeat goes out every
minute (the backend's `heartbeat_interval_s`), and about 22 s after every Wi-Fi connection,
once the detector has measured the CSI rate with the link up.

- **Delivery** (`components/detector_app/uplink.c`):
  - it runs in a task at priority 2, below the detector, so TLS handshakes never delay
    detection;
  - waiting messages sit in a 16-message queue;
  - a message goes to NVS only when its first attempt fails;
  - retries follow the contract: backoff, `Retry-After`, and 15 minutes after 401/403.
- **Configuration** (`components/detector_app/config_store.c`). The Wi-Fi credentials, backend URL, device
  token and room come from NVS once the receiver is configured with `detector_ble`. Until then, each falls
  back to Kconfig:
  - Wi-Fi: **CSI capture configuration**;
  - backend: **WiSentry backend** (`WISENTRY_DEV_BACKEND_URL`, `WISENTRY_DEV_DEVICE_TOKEN`,
    `WISENTRY_DEV_ROOM_ID`, `WISENTRY_DEV_ROOM_NAME`).

  With no valid backend, alarms are only logged.
- **Wi-Fi.** The receiver joins only 5 GHz networks when the model needs it. It keeps
  reconnecting without rebooting, and follows a new BSSID or gateway after a reconnection.

**Testing without the real backend:**

1. Start the mock on the PC:
   `python tools\mock_backend.py --token dev-token-0123456789 --port 8080`.
2. Put the emitter in router mode, on the same network as the PC
   ([emitter README](../emitter/README.md#router-mode-alerts-over-the-internet)).
3. On the receiver, set `WISENTRY_DEV_BACKEND_URL=http://<PC IP>:8080`, the same token,
   and `WISENTRY_ALLOW_HTTP=y`.

The mock prints every event and heartbeat, plus the push it would send to the app.
`--fail 503 --fail-count 3 --retry-after 5` exercises the retries.
