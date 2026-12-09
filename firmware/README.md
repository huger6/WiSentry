# ESP32-C5 firmware

Each firmware is its own ESP-IDF project. The code the receivers share lives once, in
`components/`.

| Folder | Firmware | Flash it for |
|---|---|---|
| [`collector/`](collector/README.md) | Receiver that streams CSI to `serial_collector.py` over USB. No model. | Recording datasets |
| [`detector/`](detector/README.md) | Receiver with the on-device fall detector and alerts, to the backend over Wi-Fi or over LoRaWAN. Optionally also streams to `serial_collector.py`, to watch the detector live. | Testing the detector; the final product |
| [`emitter/`](emitter/README.md) | SoftAP that answers the receiver's pings, with an optional router mode | The second board, always |
| `components/` | Shared code, not a project | — |

The shared components:

- **`components/csi_receiver/`**: everything both receivers need.
  - Wi-Fi station (`wifi_connection.c`), pings to the gateway (`traffic_generator.c`), the
    CSI callback and pool (`tasks/csi_capture.c`), and the STAT counters (`diagnostics.c`).
  - The USB collector protocol: `tasks/telemetry.c`, `host_session.c`, `protocol_codec.c`
    and `session_fsm.c` ([protocol](../docs/protocol.md)).
  - Its settings appear in menuconfig under **CSI capture configuration**.
- **`components/fall_inference/`**: the pure-C fall detector. It has no ESP-IDF headers, so
  the host tests compile the same files. Only the detector uses it.
- **`components/lora_comms/`**: LoRaWAN EU868 uplinks (ABP, RadioLib) through the SX1276
  LoRa Bee, and the 5-byte payload they carry. Only the detector uses it, when its alerts
  go over LoRa ([LoRaWAN](../docs/lorawan_test.md)). Its settings appear in menuconfig under
  **WiSentry LoRaWAN radio**.

A change to a component reaches both receivers at their next build. Settings are not
shared: each project has its own `sdkconfig`. A setting both receivers should use, such as
the ping interval, must be changed in `collector/sdkconfig` and in `detector/sdkconfig`.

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
- it reads the declared values (ping interval, timeouts) from that project's `sdkconfig`;
- it warns when the receiver is not running `collector`.

Captures recorded before 2026-11-26 store only the version. The boot log of every project
also prints its project name and version.

## Build and flash

The ESP-IDF environment must be active. From the repository root:

```powershell
cd firmware\collector        # or firmware\detector, firmware\emitter
idf.py build
idf.py flash monitor         # Ctrl+] closes the monitor
```

Do not run `idf.py set-target`. Every tracked `sdkconfig` already targets the esp32c5, and
`set-target` would rebuild it from `sdkconfig.defaults`, dropping any setting that is only
in `sdkconfig`. That is how CSI got switched off in the collector on 2026-11-26.
`tests/test_firmware_layout.py` now checks that both receivers enable CSI in both files.

Each project has its own `build` folder. The old `firmware\build`, from before this layout,
is no longer used and can be deleted.

To switch a board between `collector` and `detector`, run `idf.py flash` from the other
project. A plain `flash` rewrites the bootloader, the partition table and the application.
The two projects use different partition tables: the collector uses the default single-app
table, and the detector uses [`detector/partitions.csv`](detector/partitions.csv). The NVS
partition is in the same place in both, so the detector keeps its provisioned
configuration.

## Board

Both receivers and the emitter run on the DFRobot FireBeetle 2 ESP32-C5 (DFR1222,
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
