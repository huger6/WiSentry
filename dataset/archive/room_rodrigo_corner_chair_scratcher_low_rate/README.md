# room_rodrigo captures with a failing link (archived 2026-12-09)

The 8 room_rodrigo captures of 2026-12-08, recorded on branch `academy_2_12` in setup `corner_chair_scratcher` of `dataset/rooms.json` (ESP32 `canto cadeira`, emitter `canto arranhador`), with receiver firmware `wisentry_detector/3c6140b`.

| Label | Captures | Generations | Length |
|---|---|---|---|
| `sitting` | 1 | 761 | 300 s |
| `fall_forward` | 1 | 762 | 20 s |
| `stumble_recovered` | 1 | 763 | 20 s |
| `drop_object` | 4 | 764–767 | 19–20 s each |
| `random` | 1 | 768 | 313 s |

## Why they were archived

None of them can be used for training:

- **The CSI rate is about a quarter of normal.** The receiver got 24–28 CSI frames per second instead of about 100, and only 15 ping replies per second. No capture has a 3 s stretch without gaps, so training drops all of them. The frames arrive in bursts of about 9 separated by silences of about 0.37 s (812 such gaps in the 313 s of test768).
- **The frames were missing on the Wi-Fi side, not on USB.** The receiver's own detector task counted the same rate (about 260 frames per 10 s), and the host saw no CRC errors, resyncs, sequence gaps, disconnections or restarts.
- **No capture has an F9 marker**, including the six event captures, which training needs to place the event.

The RSSI was −59 to −66 dBm. The 152 room_rodrigo captures of 2026-12-01 in the same setup range from −62 to −50 dBm (median −54) and all ran at 100 ping replies per second, so the weaker signal alone does not explain the rate.

The probable cause, not confirmed, is the emitter's router mode (`CONFIG_EMITTER_UPLINK_ENABLE`, on in the tracked `firmware/emitter/sdkconfig` since 2026-12-03). When its upstream network is not available, the emitter retries at once, without a pause, and each attempt scans the 5 GHz channels with the radio that also serves the SoftAP, so the receiver's pings go unanswered meanwhile. In these captures the receiver could not resolve the backend's hostname, which fits a missing upstream. The 2026-12-01 captures predate router mode. The emitter's serial log would show `Upstream ... lost (reason ...); retrying` repeatedly if this is the cause.

## Generation numbers

The branch started from generation 760, so generations 761–768 here repeat those of kitchen_mateus captures already in `dataset/raw/` (recorded 2026-12-02). `shift_markers`, `check_recording --from/--last` and `clear_generation.ps1` identify captures by this number. Rename a capture to a new generation (the next value of `generation.txt`, then update the file) before moving it back to `dataset/raw/`.

## Layout

The same as `dataset/raw/<label>/`: the capture CSV, its `.events.csv`, and `logs/<stem>/` with the `.log` and `.meta.json`. The `.stats.csv` files are not tracked in git, as in `raw/`.
