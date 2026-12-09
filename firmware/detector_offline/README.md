# Offline detector firmware

The [detector](../detector/README.md) without the network side, for recording datasets where
the emitter has no Internet:

- it captures CSI and streams it to `serial_collector.py` over USB, like the detector;
- it runs the same fall detector and default model on every frame;
- it never contacts the backend, so the emitter does not need router mode;
- it always joins the emitter set in menuconfig (**CSI capture configuration**, `WIFI_SSID`
  and `WIFI_PASSWORD`). A Wi-Fi network, backend URL or token that a setup with
  `detector_ble` left in NVS is ignored, so a board that was set up for a home network still
  joins the emitter.

Its `sdkconfig`, `sdkconfig.defaults` and [`partitions.csv`](partitions.csv) are copies of the
detector's, so captures are recorded under the same conditions (ping interval, filters,
diagnostics). Settings are not shared between projects: change a capture setting here too
when you change it in the detector.

## Build and flash

```powershell
cd firmware\detector_offline
idf.py build
idf.py flash monitor
```

Pair it with [`emitter_offline`](../emitter_offline/README.md), the emitter without router
mode, and flash and start the emitter first. Router mode without its upstream network probably
keeps the emitter scanning, and the CSI rate falls to about 25 frames per second.

At boot the console prints `Offline detector: no backend, falls are only logged; joining
<SSID>`. Captures recorded with it carry the firmware ID `wisentry_detector_offline/<version>`
in their `.meta.json`.

## Where the detected falls go

The detector task logs each alarm, and about 20 s later its severity. During a collector
session these lines are written to the capture's `.log`
(`dataset/raw/<label>/logs/<stem>/<stem>.log`):

```
W (…) inference: ALARM t_us=1271903279 p=830/1000 event=0
W (…) inference: SEVERITY alarm_t_us=1271903279 severity=no_recovery samples=…
```

- `t_us` is in the same time base as the device timestamp of the capture CSV (the second
  column of each `CSI` row, in µs), and as the `device_timestamp_us` of the F9 markers in
  `.events.csv`. `(t_us − first CSI timestamp) / 1e6` gives the alarm's time in seconds since
  the first CSI frame, the time base of the figures, `check_recording` and `evaluate replay`.
- `p` is the highest window probability, in thousandths.
- `event` is always 0: no event is sent.
- `severity` is `recovered`, `no_recovery` or `unknown`.

The collector does not print these lines on the console; they are only in the `.log`.

The detector's statistics line follows every 10 s, as in the detector
([log lines](../../docs/firmware-validation.md)).
