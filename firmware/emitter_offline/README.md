# Emitter without Internet

A frozen copy of the emitter of commit `5952499` (2026-12-02): the SoftAP the datasets were
recorded with before router mode was turned on in [`emitter`](../emitter/README.md) on
2026-12-03. Its code and `sdkconfig` are those of that commit, the same as the emitter still on
`main`. Router mode is in the code but off in this `sdkconfig`, so it has no station interface,
no NAPT and no Internet check, and it never leaves its channel. Only the project name differs
(`wisentry_emitter_offline`).

Use it with the [offline detector](../detector_offline/README.md), the receiver of the same
commit. [`emitter`](../emitter/README.md) is the one to flash when the receiver must reach the
backend.

| Setting (menuconfig, **CSI emitter configuration**) | Value |
|---|---|
| SoftAP SSID / password | `WiSentry-Emitter` / `wisentry-csi`, the receivers' default `WIFI_SSID` and `WIFI_PASSWORD` |
| Channel | 36 (5 GHz only) |
| Beacon interval | 100 TU |

## Build and flash

Flash and start the emitter before the receiver.

```powershell
cd firmware\emitter_offline
idf.py build
idf.py flash monitor
```

At boot it prints `beacon_tu requested=100 applied=100 …` and
`SoftAP started: SSID=WiSentry-Emitter band=5 GHz channel=36`, and never `Router mode`.
