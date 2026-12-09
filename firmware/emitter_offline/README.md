# Emitter without Internet

The second board's SoftAP exactly as it was before router mode existed: the code, menu and
`sdkconfig` of commit `ea91b1d` (2026-11-15), which recorded the datasets until router mode
was turned on in [`emitter`](../emitter/README.md) on 2026-12-03. Its `sdkconfig` is the
emitter configuration still on `main`. It has no station interface, no NAPT and no Internet
check, so it never leaves its channel.

Use it with the [offline detector](../detector_offline/README.md) where there is no upstream
network. [`emitter`](../emitter/README.md) is the one to flash when the receiver must reach
the backend.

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
