# Offline detector firmware

A frozen copy of the receiver of commit `5952499` (2026-12-02), the detector the datasets were
recorded with before router mode was turned on in the emitter (firmware ID
`wisentry_detector/b000845` in the captures of 2026-11-30 to 2026-12-02, all at about 100 CSI
frames per second). Pair it with [`emitter_offline`](../emitter_offline/README.md), the emitter
of the same commit.

| Part | Source |
|---|---|
| `main/` | `firmware/detector/main` of `5952499`: start-up, detector task, model store, stored configuration and the alerts to the backend of that time |
| `components/csi_receiver`, `components/fall_inference` | `firmware/components` of `5952499`. ESP-IDF uses a project's own `components/` folder, and this project sets no `EXTRA_COMPONENT_DIRS`, so later changes to `firmware/components` do not reach it. |
| `sdkconfig`, `sdkconfig.defaults`, `partitions.csv` | `firmware/detector` of `5952499` (ESP-IDF 6.1.0). The capture settings are the same as today's detector. |
| Default model | `20261122_191737_cnn_gru_capture_6957fa`, the default of that time (not today's 4-room student) |

Only the project name differs (`wisentry_detector_offline`), so captures recorded with it carry
the firmware ID `wisentry_detector_offline/<version>` and the collector reads this folder's
`sdkconfig`.

## Behaviour (that of 2026-12-02)

- It records like the detector: CSI, STAT and LOG over USB to `serial_collector.py`, with the
  detector running on every frame.
- **Wi-Fi:** the network saved in NVS by a setup, otherwise `WIFI_SSID` (`WiSentry-Emitter`). A
  board that was set up for another network with `detector_ble` joins that network; erase the
  flash (`idf.py erase-flash`) before flashing to fall back to the emitter.
- **Backend:** the development URL is empty, so alarms are only logged, unless a setup saved a
  backend URL and token in NVS. Without Internet those attempts fail without affecting capture.

## Build and flash

Flash and start the emitter first.

```powershell
cd firmware\detector_offline
idf.py build
idf.py flash monitor
```

## Where the detected falls go

The detector task is the same as today's. During a collector session its lines are written to the
capture's `.log` (`dataset/raw/<label>/logs/<stem>/<stem>.log`):

```
W (…) inference: ALARM t_us=1271903279 p=830/1000 event=0
W (…) inference: SEVERITY alarm_t_us=1271903279 severity=no_recovery samples=…
```

- `t_us` is in the time base of the capture CSV (the second column of each `CSI` row, in µs)
  and of the F9 markers in `.events.csv`.
- `p` is the highest window probability, in thousandths; `event` is 0 when nothing is sent.
- `severity` (about 20 s later) is `recovered`, `no_recovery` or `unknown`.

The collector does not print these lines on the console; they are only in the `.log`.
