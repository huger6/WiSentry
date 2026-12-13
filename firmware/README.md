# ESP32-C5 firmware

Each firmware is its own ESP-IDF project. The code the receivers share lives once, in
`components/`.

| Folder | Firmware | Flash it for |
|---|---|---|
| [`collector/`](collector/README.md) | Receiver that streams CSI to `serial_collector.py` over USB. No model. | Capture without a model |
| [`detector/`](detector/README.md) | Receiver with the on-device fall detector and alerts to the backend. Also streams to `serial_collector.py`, while the detector runs. | Recording datasets; testing the detector without setup |
| [`detector_ble/`](detector_ble/README.md) | The detector, plus setup over Bluetooth or USB: Wi-Fi, room, backend, model and firmware. | The final product; trying the mobile app |
| [`detector_offline/`](detector_offline/README.md) | Frozen copy of the receiver of commit `5952499` (2026-12-02), with that commit's components in its own `components/` | Recording with the firmware of the last datasets before router mode |
| [`emitter/`](emitter/README.md) | SoftAP that answers the receiver's pings, with an optional router mode | The second board, when the receiver must reach the backend |
| [`emitter_offline/`](emitter_offline/README.md) | Frozen copy of the emitter of commit `5952499`, router mode off: SoftAP only | The second board, for recording without an upstream network |
| `components/` | Shared code, not a project | — |

The shared components:

- **`components/csi_receiver/`**: everything both receivers need.
  - Wi-Fi station (`wifi_connection.c`), pings to the gateway (`traffic_generator.c`), the
    CSI callback and pool (`tasks/csi_capture.c`), and the STAT counters (`diagnostics.c`).
  - The USB collector protocol: `tasks/telemetry.c`, `host_session.c`, `protocol_codec.c`
    and `session_fsm.c` ([protocol](../docs/protocol.md)).
  - Its settings appear in menuconfig under **CSI capture configuration**.
- **`components/fall_inference/`**: the pure-C fall detector. It has no ESP-IDF headers, so
  the host tests compile the same files. Both detectors use it.
- **`components/detector_app/`**: what both detectors add around it: the detector task, the
  model store and its default model, the stored configuration, and the alerts: to the backend
  over Wi-Fi, plus a LoRa fall message while Wi-Fi is down (`alert_transport.c`). Its
  settings appear under **WiSentry fall detection**, **WiSentry alert transports** and
  **WiSentry backend**.
- **`components/lora_comms/`**: LoRaWAN uplinks through a Dragino LoRa Bee (SX1276) with
  RadioLib, a managed component that the first build downloads (pinned in
  `detector/dependencies.lock`, ignored by git). Only `detector` uses
  it; `detector_ble` excludes it. The ABP keys go in the gitignored `lora_secrets.h` (from
  `lora_secrets.h.example`); without them LoRa stays off. Its settings appear under
  **WiSentry LoRaWAN radio** ([LoRaWAN test](../docs/lorawan_test.md)).
- **`components/provisioning/`**: pure C. The configuration rules, and the setup messages
  ([setup](../docs/provisioning.md)). Only `detector_ble` uses the messages.

A change to a component reaches every receiver at its next build. Settings are not shared:
each project has its own `sdkconfig`. A setting that all receivers should use, such as the
ping interval, must be changed in each one.

## Which firmware is on the board?

A receiver identifies itself as `<project>/<version>`, for example
`wisentry_collector/7551e61-dirty`:

- `<project>` is the CMake project name, always `wisentry_<folder>`.
  `tests/test_firmware_layout.py` keeps names and folders aligned.
- `<version>` is `git describe --always --tags --dirty` at build time. `-dirty` means the
  build included uncommitted changes.

`serial_collector.py` gets this ID in the START_ACK of every capture:

- it prints the ID;
- it stores it as `firmware_id` in the capture's `.meta.json`;
- it reads the declared values (ping interval, timeouts) from that project's `sdkconfig`.

Captures recorded before 2026-11-26 store only the version. The boot log of every project
also prints its project name and version.

## Build and flash

The ESP-IDF environment must be active. From the repository root:

```powershell
cd firmware\collector        # or firmware\detector, firmware\detector_ble, firmware\detector_offline, firmware\emitter, firmware\emitter_offline
idf.py build
idf.py flash monitor         # Ctrl+] closes the monitor
```

Do not run `idf.py set-target`. Every tracked `sdkconfig` already targets the esp32c5, and
`set-target` would rebuild it from `sdkconfig.defaults`, dropping any setting that is only
in `sdkconfig`. That is how CSI got switched off in the collector on 2026-11-26.
`tests/test_firmware_layout.py` now checks that every receiver enables CSI in both files.

Each project has its own `build` folder. The old `firmware\build`, from before this layout,
is no longer used and can be deleted.

To switch a board between projects, run `idf.py flash` from the other
project. A plain `flash` rewrites the bootloader, the partition table and the application.
The collector uses the default single-app partition table. Every detector uses the same one
([`detector/partitions.csv`](detector/partitions.csv)). The NVS partition is in the same
place in all of them, so a detector keeps its configuration.

## Board

The receivers and the emitter run on the DFRobot FireBeetle 2 ESP32-C5 (DFR1222,
[wiki](https://wiki.dfrobot.com/dfr1222/)):

- 4 MB flash, no PSRAM;
- onboard LED on GPIO15, BOOT button on GPIO28.

The chip has no floating-point unit, which shapes the on-device inference
([model package](../docs/model_package.md)).

## Shared receiver configuration

Run `idf.py menuconfig` in the receiver project and open **CSI capture configuration**. The
options are defined in `components/csi_receiver/Kconfig.projbuild` and mapped to C names in
`components/csi_receiver/csi_config.h`.

- **Emitter credentials.** `WIFI_SSID` and `WIFI_PASSWORD` must match the emitter. The
  detector uses them only until it is provisioned.
- **Pings.** `PING_INTERVAL_MS` (10 ms by default) sets the CSI rate. A request goes out
  every interval whether or not the earlier ones were answered. `PING_TIMEOUT_MS` (30 ms)
  only decides when an unanswered request counts as `ping_timeout` in STAT.
- **Pool.** `CONFIG_CSI_POOL_SLOTS` sizes the static pool. Tune it with the STAT free-heap
  and pool-exhaustion counters.
- **USB transmit.** `CONFIG_TELEMETRY_INTERRUPT_TX` selects the buffered interrupt-driven
  USB path, or the default busy-wait path for hardware comparison.
- **Frame-type filter.** `CONFIG_CSI_FILTER_FRAME_TYPE` is on by default and accepts only
  `CONFIG_CSI_ACCEPTED_FRAME_KEY` (default `0x28`: type 2, subtype 8, QoS data).
  - The filter runs after the emitter BSSID check and before sequence assignment and
    timestamp jitter measurement.
  - A frame with no readable header is accepted.
- **Frame diagnostics.** `CONFIG_CSI_FRAME_DIAGNOSTICS` is off by default. When on, it
  counts frame-control, PHY rate/format and payload-length histograms for frames that pass
  the emitter BSSID filter.
  - The Wi-Fi callback runs about 100 times per second. This option adds only bounded
    table lookups and counter increments there, with no logging, locks or packet copies.
  - The three cumulative WARN lines are emitted beside each STAT (every 1000 ms by default).
  - It uses about 232 bytes of static RAM. When it is off, the code and storage are
    compiled out.
  - Histogram A is updated before the frame-type filter, so rejected frame types remain
    visible. A missing header is counted as `hdr_null`.
  - The type-rejected counter is logged only with diagnostics on, and is not part of STAT.

Two health checks follow from the filters:

- `rx` counts every driver callback before any filter. `rx - ping_ok` therefore includes
  about 0.9 beacons per second.
- The post-filter check is `queued - ping_ok`, which should stay near zero.

The USB stream uses the versioned CSI/STAT/LOG framing defined in
[`../docs/protocol.md`](../docs/protocol.md). The timestamp source is chosen on the device
after measuring the jitter of both clocks.

## Cleaning

```powershell
idf.py clean
idf.py fullclean
```

Run them in the project folder. `fullclean` also removes the `build` directory and all
generated files.
