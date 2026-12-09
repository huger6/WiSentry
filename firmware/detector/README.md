# Detector firmware

This is the receiver with the on-device fall detector, and the basis of the final product.
It captures CSI like the [collector](../collector/README.md), runs the detector on every
frame and sends alerts: to the backend over Wi-Fi, or over LoRaWAN
([alert transport](#alert-transport-wi-fi-or-lorawan)).

| Code | Where |
|---|---|
| Wi-Fi, pings, CSI capture, STAT diagnostics, USB collector protocol | [`components/csi_receiver`](../README.md) (shared with the collector) |
| The pure-C detector: package parser, signal path, int8/int16 network, alarm rule | `components/fall_inference` |
| LoRaWAN radio and payload | `components/lora_comms` |
| Start-up, detector task, model store, configuration, alerts | `main/` |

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
| `otadata`, `ota_0`, `ota_1` | 8 KB, 2 × 1792 KB | `idf.py flash` writes the application to `ota_0`. `ota_1` is reserved for future updates over the air. |
| `model` | 256 KB | The model package uploaded through [provisioning](../../docs/provisioning.md), if any. Otherwise the default package embedded in the application runs. |
| `coredump` | 64 KB | Reserved for `CONFIG_ESP_COREDUMP_ENABLE_TO_FLASH` |

## Fall detection

The detector (`components/fall_inference`, pure C) runs on every CSI frame:

- **Model.** A model package ([format](../../docs/model_package.md)) holds the signal
  processing, the int8/int16 network and the alarm rule.
  - The default package is built in from `main/model/default_model.wsm`.
  - An uploaded package in the `model` partition replaces it when it validates.
- **Tasks.** The detector task runs at priority 3, below telemetry. CSI capture stays on
  even without a USB session.
- **Output.** Alarms, severities and statistics go to the log, so they appear in the
  collector's `.log` file during a session.
  [`docs/firmware-validation.md`](../../docs/firmware-validation.md) lists the log lines
  and the measurements still pending.
- **Configuration.** The options are under **WiSentry fall detection** in menuconfig.
  Turning `WISENTRY_INFERENCE_ENABLE` off leaves capture only. For dataset recording, use
  the collector instead.
- **Changing the default model:**

  ```powershell
  python -m ml_pipeline.training.export build <run_id> --output firmware\detector\main\model\default_model.wsm
  ```

  Add `--float-reference` to let the boot benchmark also time the float engine.

The inference sources are compiled with `-O2` even in debug builds. The host tests compile
the same files with clang, gcc or MSVC and compare them with the training code.

## USB collector protocol and production build

`WISENTRY_USB_COLLECTOR` (under **WiSentry fall detection**) is on by default:

- In a session, `serial_collector.py` records CSI, STAT and LOG while the detector runs.
  This is for watching the detector live, not for datasets: the collector warns that the
  firmware is not `collector`.
- The telemetry task copies each frame to the detector through
  `telemetry_set_frame_observer(inference_feed)`.

Turn it off for a receiver that only detects (the production build):

- the USB protocol, the telemetry and host-session tasks and their buffers are left out;
- the detector drains the capture queue itself, without copying frames;
- logs go to the plain console.

The option can only be turned off while `WISENTRY_INFERENCE_ENABLE` is on.

## Alert transport: Wi-Fi or LoRaWAN

**WiSentry alert transport** (`WISENTRY_ALERT_TRANSPORT`) chooses where alarms, severities
and heartbeats go. `main/alert_transport.c` routes them:

- **Wi-Fi**: HTTPS to the backend, below.
- **LoRaWAN**: 5-byte uplinks through The Things Network; the backend uplink does not
  start. It is the default for now, for debugging; it is meant to become a fallback for the
  Wi-Fi uplink later. Wiring, credentials, payload, duty cycle and the standalone radio test
  are in [`docs/lorawan_test.md`](../../docs/lorawan_test.md).

Wi-Fi to the access point stays on with either transport: it is the CSI source.

## Alerts to the backend

With the Wi-Fi transport, each alarm is sent to the backend twice ([contract](../../docs/backend_api.md)): `detected`
at once, then `assessed` with the severity about 20 s later. A heartbeat goes out every
5 minutes and after every Wi-Fi connection.

- **Delivery** (`main/uplink.c`):
  - it runs in a task at priority 2, below the detector, so TLS handshakes never delay
    detection;
  - waiting messages sit in a 16-message queue;
  - a message goes to NVS only when its first attempt fails;
  - retries follow the contract: backoff, `Retry-After`, and 15 minutes after 401/403.
- **Configuration** (`main/config_store.c`). The Wi-Fi credentials, backend URL, device
  token and room come from NVS once the receiver is provisioned. Until then, each falls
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
